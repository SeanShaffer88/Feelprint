"use strict";
const $ = (s) => document.querySelector(s),
  token = $("meta[name=token]").content;
let project = {
    schema: "feelprint-project-v1",
    event_name: "dash",
    unit: "character-height",
  },
  report = null,
  timeline = [],
  playing = null;
const states = {},
  colors = { reference: "#56d9ce", build: "#ffc37a" };
function status(s) {
  $("#status").textContent = s;
}
async function api(path, value, raw = false) {
  const r = await fetch(path, {
    method: "POST",
    headers: {
      "X-Feelprint-Token": token,
      ...(raw ? {} : { "Content-Type": "application/json" }),
    },
    body: raw ? value : JSON.stringify(value),
  });
  const v = await r.json();
  if (!r.ok) throw Error(v.error);
  return v;
}
function collect() {
  project.event_name = $("#event").value;
  project.unit = $("#unit").value;
  return project;
}
function invalidate() {
  report = null;
  timeline = [];
  stop();
  $("#metrics").replaceChildren();
  $("#position").textContent = "";
  $("#alignedTime").textContent =
    "Marks changed. Compare again to update results.";
  drawOverlay();
}
function stop() {
  if (playing) clearTimeout(playing);
  playing = null;
  $("#play").textContent = "Play";
}
function trackUI(key, title) {
  const el = document.createElement("section");
  el.className = "track " + key;
  el.innerHTML = `<h2>${title}</h2><input class="file" aria-label="${title} video" type="file" accept="video/*"><div class="small filename">No clip loaded</div><canvas width="640" height="360" aria-label="${title} image: click a landmark"></canvas><div class="scrub"><button class="prev">Previous</button><input class="seek" aria-label="${title} frame slider" type="range" min="0" max="0" value="0"><button class="next">Next</button><label>Frame <input class="frame" aria-label="${title} frame" type="number" min="0" value="0"></label></div><output class="time">Video time -</output><div class="controls"><button class="event">Use frame as event</button><button class="remove">Remove mark</button><button class="calibrate">Set scale - two clicks</button></div><div class="controls"><label>Pixels / unit <input class="scale" type="number" value="100" min="0.001" step="any"></label><label>Landmark <input class="landmark" value="character center"></label></div><p class="small details">Click the same visible landmark on each desired frame. Mark the event frame too. For scale, click two points one shared unit apart.</p>`;
  $("#tracks").append(el);
  const find = (s) => el.querySelector(s),
    c = find("canvas"),
    ctx = c.getContext("2d");
  const s = (states[key] = { el, frame: 0, img: null, generation: 0, cal: [] });
  function current() {
    return project[key];
  }
  s.draw = () => {
    ctx.clearRect(0, 0, c.width, c.height);
    if (!s.img) return;
    ctx.drawImage(s.img, 0, 0, c.width, c.height);
    const p = current()?.marks[s.frame];
    if (p) {
      ctx.strokeStyle = colors[key];
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(p[0], p[1], 8, 0, 7);
      ctx.moveTo(p[0] - 14, p[1]);
      ctx.lineTo(p[0] + 14, p[1]);
      ctx.moveTo(p[0], p[1] - 14);
      ctx.lineTo(p[0], p[1] + 14);
      ctx.stroke();
    }
    s.cal.forEach((p) => {
      ctx.fillStyle = "#fff";
      ctx.fillRect(p[0] - 3, p[1] - 3, 6, 6);
    });
  };
  s.render = () => {
    const t = current();
    if (!t) return;
    find(".seek").max = t.clip.times.length - 1;
    find(".frame").max = t.clip.times.length - 1;
    find(".seek").value = find(".frame").value = s.frame;
    find(".scale").value = t.pixels_per_unit;
    find(".landmark").value = t.landmark;
    find(".filename").textContent =
      `${t.clip.name} - ${t.clip.times.length} decoded frames`;
    find(".time").textContent =
      `Video ${t.clip.times[s.frame].toFixed(4)} s - aligned ${(t.clip.times[s.frame] - t.clip.times[t.event]).toFixed(4)} s - event frame ${t.event}`;
    find(".details").textContent =
      `${Object.keys(t.marks).length} manual marks. Click a landmark; arrows step decoded frames. Scale = pixels per ${$("#unit").value}.`;
    const n = ++s.generation;
    const im = new Image();
    im.onload = () => {
      if (n !== s.generation) return;
      c.width = t.clip.width;
      c.height = t.clip.height;
      s.img = im;
      s.draw();
    };
    im.onerror = () =>
      status(
        "Frame unavailable. Reimport the local clip if this project was moved.",
      );
    im.src = `/frame/${t.clip.id}/${s.frame}`;
  };
  s.seek = (n) => {
    if (!current() || !Number.isFinite(n)) return;
    s.frame = Math.max(
      0,
      Math.min(current().clip.times.length - 1, Math.round(n)),
    );
    s.render();
  };
  find(".file").onchange = async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      status("Extracting locally-");
      e.target.disabled = true;
      const clip = await api(
        "/api/import?name=" + encodeURIComponent(f.name),
        f,
        true,
      );
      project[key] = {
        clip,
        event: 0,
        pixels_per_unit: 100,
        landmark: "character center",
        marks: {},
      };
      s.frame = 0;
      s.cal = [];
      s.calibrating = false;
      invalidate();
      s.render();
      status(
        "Clip ready. Mark a landmark on the event frame and neighboring frames.",
      );
    } catch (e) {
      status(e.message);
    } finally {
      e.target.disabled = false;
    }
  };
  find(".prev").onclick = () => s.seek(s.frame - 1);
  find(".next").onclick = () => s.seek(s.frame + 1);
  find(".seek").oninput = (e) => s.seek(+e.target.value);
  find(".frame").onchange = (e) => s.seek(+e.target.value);
  find(".event").onclick = () => {
    if (!current()) return;
    current().event = s.frame;
    invalidate();
    s.render();
  };
  find(".remove").onclick = () => {
    if (!current()) return;
    delete current().marks[s.frame];
    invalidate();
    s.render();
  };
  find(".scale").onchange = (e) => {
    if (!current()) return;
    current().pixels_per_unit = +e.target.value;
    invalidate();
  };
  find(".landmark").onchange = (e) => {
    if (!current()) return;
    current().landmark = e.target.value;
    invalidate();
  };
  find(".calibrate").onclick = () => {
    if (!current()) return;
    s.cal = [];
    s.calibrating = !s.calibrating;
    status(
      s.calibrating
        ? "Click two image points exactly one shared unit apart. Click Set scale again to cancel."
        : "Scale selection canceled.",
    );
  };
  c.onclick = (e) => {
    if (!current() || !s.img) return;
    const r = c.getBoundingClientRect();
    const p = [
      ((e.clientX - r.left) * c.width) / r.width,
      ((e.clientY - r.top) * c.height) / r.height,
    ];
    if (s.calibrating) {
      s.cal.push(p);
      if (s.cal.length === 2) {
        const d = Math.hypot(p[0] - s.cal[0][0], p[1] - s.cal[0][1]);
        if (d > 0) {
          current().pixels_per_unit = d;
          invalidate();
          status(
            "Scale set. Select the same unit independently in the other clip.",
          );
        }
        s.cal = [];
        s.calibrating = false;
        s.render();
      } else s.draw();
    } else {
      current().marks[s.frame] = p;
      invalidate();
      s.render();
    }
  };
}
trackUI("reference", "Reference");
trackUI("build", "Your build");
function drawOverlay() {
  const c = $("#overlay"),
    ctx = c.getContext("2d");
  ctx.clearRect(0, 0, c.width, c.height);
  ctx.strokeStyle = "#233b41";
  ctx.lineWidth = 1;
  for (let x = 0; x < c.width; x += 50) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, c.height);
    ctx.stroke();
  }
  if (!report) return;
  const points = [...report.reference.samples, ...report.build.samples];
  const xs = points.map((p) => p.x),
    ys = points.map((p) => p.y);
  const minX = Math.min(...xs),
    maxX = Math.max(...xs),
    minY = Math.min(...ys),
    maxY = Math.max(...ys),
    scale = Math.min(
      900 / Math.max(maxX - minX, 1),
      240 / Math.max(maxY - minY, 1),
    );
  const xy = (p) => [50 + (p.x - minX) * scale, 280 - (p.y - minY) * scale];
  for (const k of ["reference", "build"]) {
    ctx.strokeStyle = colors[k];
    ctx.lineWidth = 3;
    ctx.beginPath();
    report[k].samples.forEach((p, i) => {
      const [x, y] = xy(p);
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    });
    ctx.stroke();
    report[k].samples.forEach((p) => {
      const [x, y] = xy(p);
      ctx.fillStyle = colors[k];
      ctx.beginPath();
      ctx.arc(x, y, 3, 0, 7);
      ctx.fill();
    });
    const t = timeline[+$("#aligned").value];
    if (t !== undefined) {
      const p = interp(report[k].samples, t);
      if (p) {
        const [x, y] = xy(p);
        ctx.beginPath();
        ctx.arc(x, y, 8, 0, 7);
        ctx.stroke();
      }
    }
  }
  ctx.fillStyle = "#cadbdd";
  ctx.font = "14px Segoe UI";
  ctx.fillText(
    "Reference: teal  -  Your build: amber  -  +Y up  -  " + project.unit,
    18,
    22,
  );
}
function interp(rows, t) {
  for (let i = 0; i < rows.length; i++) {
    if (Math.abs(rows[i].aligned_seconds - t) < 1e-8) return rows[i];
    if (rows[i].aligned_seconds > t && i) {
      const a = rows[i - 1],
        b = rows[i],
        u = (t - a.aligned_seconds) / (b.aligned_seconds - a.aligned_seconds);
      return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u };
    }
  }
  return null;
}
function scrub() {
  if (!report) return;
  const t = timeline[+$("#aligned").value];
  if (t === undefined) return;
  let labels = [];
  for (const k of ["reference", "build"]) {
    const tr = project[k],
      target = t + tr.clip.times[tr.event];
    let n = 0;
    for (let i = 1; i < tr.clip.times.length; i++)
      if (
        Math.abs(tr.clip.times[i] - target) <
        Math.abs(tr.clip.times[n] - target)
      )
        n = i;
    states[k].seek(n);
    labels.push(`${k}: frame ${n}, video ${tr.clip.times[n].toFixed(4)} s`);
  }
  $("#alignedTime").textContent =
    `Aligned video time ${t.toFixed(4)} s - ${labels.join(" - ")}. Nearest decoded frames; overlay between marks is interpolated.`;
  const a = interp(report.reference.samples, t),
    b = interp(report.build.samples, t);
  if (a && b)
    $("#position").textContent =
      `Reference (${a.x.toFixed(3)}, ${a.y.toFixed(3)}) / build (${b.x.toFixed(3)}, ${b.y.toFixed(3)}) ${project.unit}; separation ${Math.hypot(b.x - a.x, b.y - a.y).toFixed(3)} ${project.unit}. Positions between marks are estimates.`;
  drawOverlay();
}
$("#compare").onclick = async () => {
  try {
    report = await api("/api/compare", collect());
    const a = report.reference,
      b = report.build,
      d = report.differences_build_minus_reference;
    const lo = Math.max(
        a.samples[0].aligned_seconds,
        b.samples[0].aligned_seconds,
      ),
      hi = Math.min(
        a.samples.at(-1).aligned_seconds,
        b.samples.at(-1).aligned_seconds,
      );
    timeline = [
      ...new Set(
        ["reference", "build"]
          .flatMap((k) =>
            project[k].clip.times.map(
              (t) =>
                Math.round(
                  (t - project[k].clip.times[project[k].event]) * 1e9,
                ) / 1e9,
            ),
          )
          .filter((t) => t >= lo - 1e-9 && t <= hi + 1e-9),
      ),
    ].sort((a, b) => a - b);
    $("#aligned").max = Math.max(0, timeline.length - 1);
    $("#aligned").value = 0;
    $("#metrics").replaceChildren();
    for (const [label, v, unit] of [
      ["Marked span difference", d.marked_span_seconds, "s"],
      ["Sampled path difference", d.sampled_path_units, project.unit],
      ["Event video offset", d.event_video_offset_seconds, "s"],
    ]) {
      const el = document.createElement("div");
      el.className = "metric";
      const title = document.createElement("span");
      title.textContent = label;
      const val = document.createElement("b");
      val.textContent = (v >= 0 ? "+" : "") + v.toFixed(4) + " " + unit;
      const hint = document.createElement("span");
      hint.textContent = "Your build - reference";
      el.append(title, val, hint);
      $("#metrics").append(el);
    }
    scrub();
    status(
      "Comparison ready. Sparse marks estimate intervening motion; mark more frames for accuracy.",
    );
  } catch (e) {
    status(e.message);
  }
};
$("#aligned").oninput = scrub;
function step(d) {
  $("#aligned").value = Math.max(
    0,
    Math.min(timeline.length - 1, +$("#aligned").value + d),
  );
  scrub();
}
$("#back").onclick = () => {
  stop();
  step(-1);
};
$("#forward").onclick = () => {
  stop();
  step(1);
};
$("#play").onclick = () => {
  if (playing) {
    stop();
    return;
  }
  if (!timeline.length) return;
  if (+$("#aligned").value >= timeline.length - 1) $("#aligned").value = 0;
  $("#play").textContent = "Pause";
  const tick = () => {
    const i = +$("#aligned").value;
    if (i >= timeline.length - 1) {
      stop();
      return;
    }
    playing = setTimeout(
      () => {
        step(1);
        tick();
      },
      ((timeline[i + 1] - timeline[i]) * 1000) / +$("#speed").value,
    );
  };
  tick();
};
$("#save").onclick = async () => {
  try {
    await api("/api/save", collect());
    status(
      "Saved to Feelprint/data/project.json. Clip copies and frames remain local.",
    );
  } catch (e) {
    status(e.message);
  }
};
$("#restore").onclick = async () => {
  try {
    const r = await fetch("/api/project");
    const p = await r.json();
    if (!p) throw Error("No saved project yet.");
    project = p;
    $("#event").value = p.event_name;
    $("#unit").value = p.unit;
    invalidate();
    for (const k of ["reference", "build"]) {
      states[k].frame = 0;
      states[k].render();
    }
    status("Saved work restored.");
  } catch (e) {
    status(e.message);
  }
};
$("#export").onclick = async () => {
  try {
    const r = await api("/api/compare", collect());
    const blob = new Blob([JSON.stringify(r, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob),
      a = document.createElement("a");
    a.href = url;
    a.download = "feelprint-report.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    status("Report exported locally. It contains measurements, no footage.");
  } catch (e) {
    status(e.message);
  }
};
$("#event").onchange = invalidate;
$("#unit").oninput = invalidate;

$("#demo").onclick = async () => {
  try {
    const r = await fetch("/api/demo");
    const p = await r.json();
    if (!r.ok)
      throw Error(
        "Run python test_feelprint.py to generate the controlled demo.",
      );
    project = p;
    $("#event").value = p.event_name;
    $("#unit").value = p.unit;
    invalidate();
    for (const k of ["reference", "build"]) {
      states[k].frame = 0;
      states[k].render();
    }
    status(
      "Controlled synthetic demo loaded: independent 10/12 px scales and a known 0.2 s event offset. Compare marks to inspect it.",
    );
  } catch (e) {
    status(e.message);
  }
};
