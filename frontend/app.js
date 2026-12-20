/* SafeRide Shared Frontend Application Logic (Vanilla JS, Zero Frameworks) */
(function () {
  const i18n = window.SafeRideI18n;

  const CITY_VIEWS = {
    All: { center: [11.12, 77.45], zoom: 9 },
    Coimbatore: { center: [11.0168, 76.9758], zoom: 12 },
    Pollachi: { center: [10.675, 77.015], zoom: 12 },
    Tiruppur: { center: [11.115, 77.335], zoom: 12 },
    Salem: { center: [11.6643, 78.146], zoom: 12 }
  };

  const ROUTE_PRESETS = [
    {
      id: "cbe_lt",
      label: "Coimbatore: Gandhipuram → L&T Bypass Neelambur",
      start: { lat: 11.0183, lon: 76.9685 },
      end: { lat: 11.0695, lon: 77.0894 }
    },
    {
      id: "cbe_pollachi",
      label: "Coimbatore → Pollachi NH83 (Ukkadam → Pollachi Bus Stand)",
      start: { lat: 10.9905, lon: 76.9616 },
      end: { lat: 10.6589, lon: 77.0087 }
    },
    {
      id: "tiruppur_nh",
      label: "Tiruppur: Pushpa Junction → Avinashi NH544",
      start: { lat: 11.1161, lon: 77.3396 },
      end: { lat: 11.1924, lon: 77.2688 }
    },
    {
      id: "salem_bypass",
      label: "Salem: Five Roads → Kondalampatti NH44 Bypass",
      start: { lat: 11.6744, lon: 78.1338 },
      end: { lat: 11.6194, lon: 78.1376 }
    }
  ];

  function getMode() {
    return localStorage.getItem("saferide_mode") || "two_wheeler";
  }

  function setMode(mode) {
    localStorage.setItem("saferide_mode", mode === "pedestrian" ? "pedestrian" : "two_wheeler");
    syncHeaderButtons();
    document.dispatchEvent(new CustomEvent("saferide:modechange", { detail: { mode: getMode() } }));
  }

  function syncHeaderButtons() {
    const mode = getMode();
    const lang = i18n.getLang();

    document.querySelectorAll("[data-mode-btn]").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-mode-btn") === mode);
    });
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.classList.toggle("lang-active", btn.getAttribute("data-lang-btn") === lang);
    });
  }

  function wireHeaderControls() {
    document.querySelectorAll("[data-mode-btn]").forEach((btn) => {
      btn.addEventListener("click", () => setMode(btn.getAttribute("data-mode-btn")));
    });
    document.querySelectorAll("[data-lang-btn]").forEach((btn) => {
      btn.addEventListener("click", () => {
        i18n.setLang(btn.getAttribute("data-lang-btn"));
        syncHeaderButtons();
      });
    });
    syncHeaderButtons();
    i18n.applyTranslations();
  }

  function riskColor(level) {
    if (level === "High") return "#ef4444";
    if (level === "Medium") return "#f59e0b";
    return "#22c55e";
  }

  function riskBadgeClass(level) {
    if (level === "High") return "risk-badge risk-high";
    if (level === "Medium") return "risk-badge risk-medium";
    return "risk-badge risk-low";
  }

  function haversineMeters(lat1, lon1, lat2, lon2) {
    const R = 6371000;
    const toRad = (d) => (d * Math.PI) / 180;
    const dLat = toRad(lat2 - lat1);
    const dLon = toRad(lon2 - lon1);
    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
    return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  function clearEl(el) {
    while (el && el.firstChild) el.removeChild(el.firstChild);
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function animateNumber(elm, target, decimals, suffix) {
    if (!elm || Number.isNaN(Number(target))) return;
    const end = Number(target);
    const startTime = performance.now();
    const duration = 650;
    function step(now) {
      const t = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      const cur = end * eased;
      elm.textContent = (decimals > 0 ? cur.toFixed(decimals) : String(Math.round(cur))) + (suffix || "");
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function bind3DTilt(root) {
    const scope = root || document;
    scope.querySelectorAll(".tilt-3d").forEach((card) => {
      if (card.dataset.tiltBound) return;
      card.dataset.tiltBound = "1";
      card.addEventListener("mousemove", (e) => {
        const rect = card.getBoundingClientRect();
        if (!rect.width || !rect.height) return;
        const px = (e.clientX - rect.left) / rect.width;
        const py = (e.clientY - rect.top) / rect.height;
        const rx = (0.5 - py) * 7;
        const ry = (px - 0.5) * 7;
        card.style.setProperty("--mx", `${(px * 100).toFixed(1)}%`);
        card.style.setProperty("--my", `${(py * 100).toFixed(1)}%`);
        card.style.transform = `perspective(900px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) translateY(-2px)`;
      });
      card.addEventListener("mouseleave", () => {
        card.style.transform = "";
      });
    });
  }

  function initHeroCountups() {
    document.querySelectorAll("[data-countup]").forEach((node) => {
      const target = Number(node.getAttribute("data-countup"));
      const suffix = node.getAttribute("data-suffix") || "";
      animateNumber(node, target, 1, suffix);
    });
  }

  /* ======================== PAGE: RISK MAP (index.html) ======================== */
  function initHomePage() {
    const mapContainer = document.getElementById("risk-map");
    if (!mapContainer) return;

    const map = L.map("risk-map").setView(CITY_VIEWS.All.center, CITY_VIEWS.All.zoom);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    const hotspotLayer = L.layerGroup().addTo(map);
    let currentCity = "All";
    let lastSpots = [];
    let selectedSpot = null;
    let lastPrediction = null;

    const hourSelect = document.getElementById("map-hour");
    const weatherSelect = document.getElementById("map-weather");
    const detailBox = document.getElementById("spot-detail-card");

    const latInput = document.getElementById("pred-lat");
    const lonInput = document.getElementById("pred-lon");
    const roadInput = document.getElementById("pred-road");
    const lightInput = document.getElementById("pred-light");
    const juncInput = document.getElementById("pred-junc");
    const predictBtn = document.getElementById("btn-predict-risk");
    const predResult = document.getElementById("predict-result");

    function renderSpotDetail(spot) {
      selectedSpot = spot;
      clearEl(detailBox);
      if (!spot) {
        detailBox.appendChild(el("div", "item-meta", i18n.t("spot_hint")));
        return;
      }

      const mode = getMode();
      const lang = i18n.getLang();
      const alertText =
        lang === "ta"
          ? i18n.translateAlert(mode, spot.default_lighting, spot.road_type, spot.near_junction, spot.name)
          : spot.alert_message;

      const topRow = el("div", "item-card-row");
      topRow.appendChild(el("div", "item-title", spot.name + " (" + spot.city + ")"));
      topRow.appendChild(el("span", riskBadgeClass(spot.risk_level), spot.risk_level + " • " + spot.risk_score + "/100"));
      detailBox.appendChild(topRow);

      detailBox.appendChild(
        el("div", "item-meta", "Road: " + spot.road_type + " | Action: " + spot.recommended_action)
      );

      const alertDiv = el(
        "div",
        "alert-banner " + (spot.risk_level === "High" ? "alert-high" : spot.risk_level === "Medium" ? "alert-medium" : "alert-low"),
        alertText
      );
      detailBox.appendChild(alertDiv);

      const fWrap = el("div", "factor-list");
      (spot.factors || []).forEach((f) => fWrap.appendChild(el("div", "factor-pill", f)));
      detailBox.appendChild(fWrap);
    }

    async function loadHotspots() {
      const hour = Number(hourSelect.value);
      const weather = weatherSelect.value;
      const mode = getMode();

      try {
        const res = await fetch(`/hotspots?hour=${hour}&mode=${mode}&weather=${weather}`);
        if (!res.ok) throw new Error("Failed to load hotspots");
        lastSpots = await res.json();
        hotspotLayer.clearLayers();

        const filtered =
          currentCity === "All" ? lastSpots : lastSpots.filter((s) => s.city === currentCity);

        filtered.forEach((spot) => {
          const color = riskColor(spot.risk_level);
          const circle = L.circleMarker([spot.latitude, spot.longitude], {
            radius: spot.risk_level === "High" ? 10 : spot.risk_level === "Medium" ? 8 : 7,
            color: "#ffffff",
            weight: 1.5,
            fillColor: color,
            fillOpacity: 0.88
          });

          const lang = i18n.getLang();
          const popupAlert =
            lang === "ta"
              ? i18n.translateAlert(mode, spot.default_lighting, spot.road_type, spot.near_junction, spot.name)
              : spot.alert_message;

          circle.bindPopup(
            `<strong>${spot.name}</strong><br>${spot.city} • ${spot.road_type}<br>` +
              `Risk: <b>${spot.risk_score}/100 (${spot.risk_level})</b><br>` +
              `Action: ${spot.recommended_action}<br><small>${popupAlert}</small>`
          );
          circle.on("click", () => {
            renderSpotDetail(spot);
            latInput.value = spot.latitude.toFixed(4);
            lonInput.value = spot.longitude.toFixed(4);
            roadInput.value = spot.road_type;
            juncInput.value = String(spot.near_junction);
          });
          circle.addTo(hotspotLayer);
        });

        if (selectedSpot) {
          const updated = lastSpots.find((s) => s.id === selectedSpot.id);
          renderSpotDetail(updated || null);
        } else if (filtered.length > 0) {
          renderSpotDetail(filtered[0]);
        }
      } catch (err) {
        clearEl(detailBox);
        detailBox.appendChild(el("div", "alert-banner alert-high", "Error loading hotspots: " + err.message));
      }
    }

    function renderPrediction(data, inputSnapshot) {
      lastPrediction = { data, inputSnapshot };
      clearEl(predResult);

      const scoreRow = el("div", "score-row");
      const scoreVal = el("div", "score-number", data.risk_score + "/100");
      scoreVal.style.color = riskColor(data.risk_level);
      scoreRow.appendChild(scoreVal);
      scoreRow.appendChild(el("span", riskBadgeClass(data.risk_level), data.risk_level + " Risk"));
      predResult.appendChild(scoreRow);

      const lang = i18n.getLang();
      const alertMsg =
        lang === "ta"
          ? i18n.translateAlert(
              inputSnapshot.mode,
              inputSnapshot.lighting,
              inputSnapshot.road_type,
              inputSnapshot.near_junction,
              ""
            )
          : data.alert_message;

      predResult.appendChild(
        el(
          "div",
          "alert-banner " + (data.risk_level === "High" ? "alert-high" : data.risk_level === "Medium" ? "alert-medium" : "alert-low"),
          alertMsg
        )
      );

      const factorsWrap = el("div", "factor-list");
      (data.factors || []).forEach((f) => factorsWrap.appendChild(el("div", "factor-pill", f)));
      predResult.appendChild(factorsWrap);
    }

    async function runPrediction() {
      const payload = {
        lat: Number(latInput.value),
        lon: Number(lonInput.value),
        hour: Number(hourSelect.value),
        day_of_week: new Date().getDay(),
        road_type: roadInput.value,
        lighting: lightInput.value,
        weather: weatherSelect.value,
        near_junction: Number(juncInput.value),
        mode: getMode()
      };

      try {
        predictBtn.disabled = true;
        const res = await fetch("/predict-risk", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error("Prediction request failed");
        const data = await res.json();
        renderPrediction(data, payload);
      } catch (err) {
        clearEl(predResult);
        predResult.appendChild(el("div", "alert-banner alert-high", err.message));
      } finally {
        predictBtn.disabled = false;
      }
    }

    map.on("click", (e) => {
      latInput.value = e.latlng.lat.toFixed(4);
      lonInput.value = e.latlng.lng.toFixed(4);
    });

    document.querySelectorAll("[data-city-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        currentCity = btn.getAttribute("data-city-filter");
        document.querySelectorAll("[data-city-filter]").forEach((b) => {
          b.classList.toggle("active", b.getAttribute("data-city-filter") === currentCity);
        });
        const view = CITY_VIEWS[currentCity] || CITY_VIEWS.All;
        map.setView(view.center, view.zoom);
        loadHotspots();
      });
    });

    hourSelect.addEventListener("change", () => {
      loadHotspots();
      runPrediction();
    });
    weatherSelect.addEventListener("change", () => {
      loadHotspots();
      runPrediction();
    });
    predictBtn.addEventListener("click", runPrediction);

    document.addEventListener("saferide:modechange", () => {
      loadHotspots();
      runPrediction();
    });
    document.addEventListener("saferide:langchange", () => {
      if (selectedSpot) renderSpotDetail(selectedSpot);
      if (lastPrediction) renderPrediction(lastPrediction.data, lastPrediction.inputSnapshot);
      loadHotspots();
    });

    loadHotspots();
    runPrediction();
  }

  /* ======================== PAGE: ROUTE CHECK (route.html) ======================== */
  function initRoutePage() {
    const mapContainer = document.getElementById("route-map");
    if (!mapContainer) return;

    const map = L.map("route-map").setView([11.03, 77.02], 11);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);

    const routeLayer = L.layerGroup().addTo(map);
    const markerLayer = L.layerGroup().addTo(map);

    const presetSelect = document.getElementById("route-preset");
    const hourSelect = document.getElementById("route-hour");
    const weatherSelect = document.getElementById("route-weather");
    const checkBtn = document.getElementById("btn-check-route");
    const simBtn = document.getElementById("btn-sim-ride");
    const clearBtn = document.getElementById("btn-clear-route");

    const pointsLabel = document.getElementById("selected-points-label");
    const scoreCard = document.getElementById("route-score-card");
    const spotsContainer = document.getElementById("route-spots-list");
    const tipsContainer = document.getElementById("route-tips-list");
    const simBanner = document.getElementById("sim-live-banner");
    const simText = document.getElementById("sim-live-text");
    const simProgress = document.getElementById("sim-progress-fill");

    let startPt = Object.assign({}, ROUTE_PRESETS[0].start);
    let endPt = Object.assign({}, ROUTE_PRESETS[0].end);
    let clickStage = 0;
    let lastRouteData = null;
    let simTimer = null;
    let riderMarker = null;
    let simIndex = 0;

    // Populate presets
    ROUTE_PRESETS.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = p.label;
      presetSelect.appendChild(opt);
    });

    function drawEndpoints() {
      markerLayer.clearLayers();
      if (startPt) {
        L.marker([startPt.lat, startPt.lon]).bindPopup("Start").addTo(markerLayer);
      }
      if (endPt) {
        L.marker([endPt.lat, endPt.lon]).bindPopup("Destination").addTo(markerLayer);
      }
      const sTxt = startPt ? `${startPt.lat.toFixed(4)}, ${startPt.lon.toFixed(4)}` : "—";
      const eTxt = endPt ? `${endPt.lat.toFixed(4)}, ${endPt.lon.toFixed(4)}` : "—";
      pointsLabel.textContent = `Start: (${sTxt})  →  End: (${eTxt})`;
    }

    function stopSimulation() {
      if (simTimer) {
        clearInterval(simTimer);
        simTimer = null;
      }
      simBtn.textContent = i18n.t("btn_sim_ride");
      simBanner.classList.remove("sim-danger");
    }

    function renderRouteResult(data) {
      lastRouteData = data;
      routeLayer.clearLayers();

      const poly = L.polyline(data.coordinates, {
        color: data.safety_score >= 70 ? "#22c55e" : data.safety_score >= 45 ? "#f59e0b" : "#ef4444",
        weight: 5,
        opacity: 0.9
      }).addTo(routeLayer);

      map.fitBounds(poly.getBounds(), { padding: [30, 30] });

      (data.high_risk_spots || []).forEach((spot) => {
        L.circleMarker([spot.latitude, spot.longitude], {
          radius: 9,
          color: "#ffffff",
          weight: 1.5,
          fillColor: riskColor(spot.risk_level),
          fillOpacity: 0.9
        })
          .bindPopup(`<b>${spot.name}</b><br>Risk: ${spot.risk_score}/100 (${spot.risk_level})<br>${spot.distance_m} m from route`)
          .addTo(routeLayer);
      });

      // Safety score card
      clearEl(scoreCard);
      const top = el("div", "score-row");
      const num = el("div", "score-number", data.safety_score + "/100");
      num.style.color = data.safety_score >= 70 ? "#22c55e" : data.safety_score >= 45 ? "#f59e0b" : "#ef4444";
      top.appendChild(num);
      top.appendChild(el("span", riskBadgeClass(data.risk_level), data.risk_level + " Route Risk"));
      scoreCard.appendChild(top);

      const track = el("div", "progress-track");
      const fill = el("div", "progress-fill");
      fill.style.width = `${data.safety_score}%`;
      track.appendChild(fill);
      scoreCard.appendChild(track);

      const srcLabel = data.routing_source === "osrm" ? "OSRM Road Route" : "Straight-Line Fallback";
      scoreCard.appendChild(
        el("div", "item-meta", `${data.distance_km} km • ~${data.duration_min} min • ${srcLabel}`)
      );

      // High risk spots as div cards
      clearEl(spotsContainer);
      if (!data.high_risk_spots || data.high_risk_spots.length === 0) {
        spotsContainer.appendChild(el("div", "item-card", "No flagged hotspots within 300 m of this route."));
      } else {
        const mode = getMode();
        const lang = i18n.getLang();
        const hour = Number(hourSelect.value);
        const lighting = hour >= 6 && hour <= 17 ? "day" : "night_unlit";

        data.high_risk_spots.forEach((spot) => {
          const card = el("div", "item-card");
          const row = el("div", "item-card-row");
          row.appendChild(el("div", "item-title", `${spot.name} (${spot.city})`));
          row.appendChild(el("span", riskBadgeClass(spot.risk_level), `${spot.risk_level} • ${spot.risk_score}`));
          card.appendChild(row);

          card.appendChild(
            el("div", "item-meta", `${spot.distance_m} m from route • ${spot.road_type} • Action: ${spot.recommended_action}`)
          );
          const msg =
            lang === "ta"
              ? i18n.translateAlert(mode, lighting, spot.road_type, 1, spot.name)
              : spot.alert_message;
          card.appendChild(el("div", "factor-pill", msg));
          spotsContainer.appendChild(card);
        });
      }

      // 3 tips
      clearEl(tipsContainer);
      (data.tips || []).forEach((tip) => {
        tipsContainer.appendChild(el("div", "factor-pill", tip));
      });

      simBtn.disabled = !data.coordinates || data.coordinates.length < 2;
      simText.textContent = i18n.t("sim_idle");
      simProgress.style.width = "0%";
    }

    async function checkRoute() {
      if (!startPt || !endPt) return;
      stopSimulation();
      checkBtn.disabled = true;

      try {
        const res = await fetch("/route-risk", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            start: startPt,
            end: endPt,
            mode: getMode(),
            hour: Number(hourSelect.value),
            weather: weatherSelect.value
          })
        });
        if (!res.ok) throw new Error("Failed to evaluate route");
        const data = await res.json();
        renderRouteResult(data);
      } catch (err) {
        clearEl(scoreCard);
        scoreCard.appendChild(el("div", "alert-banner alert-high", err.message));
      } finally {
        checkBtn.disabled = false;
      }
    }

    function startSimulation() {
      if (!lastRouteData || !lastRouteData.coordinates || lastRouteData.coordinates.length < 2) return;
      if (simTimer) {
        stopSimulation();
        return;
      }

      const coords = lastRouteData.coordinates;
      // Downsample very dense OSRM polylines to ~55 animation steps for smooth 10-second demo
      const stepStride = Math.max(1, Math.floor(coords.length / 55));
      const path = coords.filter((_, idx) => idx % stepStride === 0);
      if (path[path.length - 1] !== coords[coords.length - 1]) {
        path.push(coords[coords.length - 1]);
      }

      simIndex = 0;
      if (riderMarker) routeLayer.removeLayer(riderMarker);
      riderMarker = L.circleMarker(path[0], {
        radius: 9,
        color: "#081020",
        weight: 2,
        fillColor: "#38bdf8",
        fillOpacity: 1
      }).addTo(routeLayer);

      simBtn.textContent = i18n.t("btn_stop_sim");

      simTimer = setInterval(() => {
        if (simIndex >= path.length) {
          stopSimulation();
          simText.textContent = "Simulation complete — arrived safely.";
          simProgress.style.width = "100%";
          return;
        }

        const pos = path[simIndex];
        riderMarker.setLatLng(pos);
        const pct = Math.round(((simIndex + 1) / path.length) * 100);
        simProgress.style.width = `${pct}%`;

        // Check proximity (~350m) to any hotspot along the route
        let nearest = null;
        let nearestDist = Infinity;
        (lastRouteData.high_risk_spots || []).forEach((spot) => {
          const d = haversineMeters(pos[0], pos[1], spot.latitude, spot.longitude);
          if (d <= 350 && d < nearestDist) {
            nearest = spot;
            nearestDist = d;
          }
        });

        if (nearest) {
          simBanner.classList.add("sim-danger");
          const mode = getMode();
          const lang = i18n.getLang();
          const hour = Number(hourSelect.value);
          const lighting = hour >= 6 && hour <= 17 ? "day" : "night_unlit";
          const alertText =
            lang === "ta"
              ? i18n.translateAlert(mode, lighting, nearest.road_type, 1, nearest.name)
              : nearest.alert_message;
          simText.textContent = `${i18n.t("sim_alert_prefix")} (${Math.round(nearestDist)} m): ${alertText}`;
        } else {
          simBanner.classList.remove("sim-danger");
          simText.textContent = i18n.t("sim_clear") + ` (${pct}%)`;
        }

        simIndex += 1;
      }, 240);
    }

    map.on("click", (e) => {
      if (clickStage === 0) {
        startPt = { lat: e.latlng.lat, lon: e.latlng.lng };
        clickStage = 1;
      } else {
        endPt = { lat: e.latlng.lat, lon: e.latlng.lng };
        clickStage = 0;
      }
      drawEndpoints();
    });

    presetSelect.addEventListener("change", () => {
      const chosen = ROUTE_PRESETS.find((p) => p.id === presetSelect.value);
      if (chosen) {
        startPt = Object.assign({}, chosen.start);
        endPt = Object.assign({}, chosen.end);
        drawEndpoints();
        checkRoute();
      }
    });

    clearBtn.addEventListener("click", () => {
      stopSimulation();
      startPt = null;
      endPt = null;
      clickStage = 0;
      routeLayer.clearLayers();
      drawEndpoints();
    });

    checkBtn.addEventListener("click", checkRoute);
    simBtn.addEventListener("click", startSimulation);
    hourSelect.addEventListener("change", checkRoute);
    weatherSelect.addEventListener("change", checkRoute);

    document.addEventListener("saferide:modechange", checkRoute);
    document.addEventListener("saferide:langchange", () => {
      if (lastRouteData) renderRouteResult(lastRouteData);
    });

    drawEndpoints();
    checkRoute();
  }

  /* ======================== PAGE: VIOLATION AI (detect.html) ======================== */
  function initDetectPage() {
    const form = document.getElementById("detect-form");
    if (!form) return;

    const fileInput = document.getElementById("media-file");
    const submitBtn = document.getElementById("btn-analyze-media");
    const summaryBox = document.getElementById("detect-summary");
    const framesGrid = document.getElementById("detect-frames");

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (!fileInput.files || fileInput.files.length === 0) return;

      const formData = new FormData();
      formData.append("file", fileInput.files[0]);

      submitBtn.disabled = true;
      clearEl(summaryBox);
      summaryBox.appendChild(el("div", "item-meta", "Running YOLOv8n inference..."));
      clearEl(framesGrid);

      try {
        const res = await fetch("/detect-violations", { method: "POST", body: formData });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Detection failed");

        clearEl(summaryBox);
        const row = el("div", "stat-grid");

        const stats = [
          { label: "Motorcycles", val: data.motorcycle_count, cls: "" },
          { label: "Persons", val: data.person_count, cls: "" },
          { label: "Triple Riding", val: data.triple_riding_count, cls: data.triple_riding_count > 0 ? "stat-red" : "stat-green" },
          { label: "No Helmet (" + (data.helmet_mode === "custom_model" ? "Custom" : "Demo Estimate") + ")", val: data.no_helmet_count, cls: data.no_helmet_count > 0 ? "stat-red" : "stat-green" }
        ];

        stats.forEach((s) => {
          const card = el("div", "stat-card tilt-3d " + s.cls);
          card.appendChild(el("div", "item-meta", s.label));
          card.appendChild(el("div", "stat-number", s.val));
          row.appendChild(card);
        });
        summaryBox.appendChild(row);
        summaryBox.appendChild(el("div", "alert-banner alert-medium", data.helmet_disclaimer));

        (data.annotated_frames || []).forEach((frame) => {
          const card = el("div", "frame-card tilt-3d");
          const img = document.createElement("img");
          img.className = "frame-thumb";
          img.src = "data:image/jpeg;base64," + frame.image_base64;
          img.alt = "Annotated frame " + frame.frame_index;
          card.appendChild(img);

          const body = el("div", "frame-body");
          const top = el("div", "item-card-row");
          top.appendChild(el("div", "item-title", `Frame #${frame.frame_index} (${frame.timestamp_sec}s)`));
          const vLabel = frame.violation_types.length ? frame.violation_types.join(", ") : "No Violations";
          top.appendChild(el("span", frame.violation_types.length ? "risk-badge risk-high" : "risk-badge risk-low", vLabel));
          body.appendChild(top);
          card.appendChild(body);
          framesGrid.appendChild(card);
        });
        bind3DTilt(summaryBox);
        bind3DTilt(framesGrid);
      } catch (err) {
        clearEl(summaryBox);
        summaryBox.appendChild(el("div", "alert-banner alert-high", err.message));
      } finally {
        submitBtn.disabled = false;
      }
    });
  }

  /* ======================== PAGE: DASHBOARD (dashboard.html) ======================== */
  function initDashboardPage() {
    const statGrid = document.getElementById("dash-stats-grid");
    if (!statGrid) return;

    const top10List = document.getElementById("dash-top10");
    const hourlyChart = document.getElementById("dash-hourly-chart");
    const actionsList = document.getElementById("dash-actions-summary");

    async function loadDashboard() {
      try {
        const res = await fetch("/dashboard-stats");
        if (!res.ok) throw new Error("Failed to load dashboard stats");
        const data = await res.json();

        clearEl(statGrid);
        const cards = [
          { key: "stat_hotspots", val: data.total_hotspots, cls: "stat-amber", sub: `High: ${data.high_risk_count} • Med: ${data.medium_risk_count} • Low: ${data.low_risk_count}` },
          { key: "stat_high_risk", val: data.high_risk_count, cls: "stat-red", sub: "Evaluated at 20:00 peak hour" },
          { key: "stat_violations", val: data.violations_detected, cls: data.violations_detected > 0 ? "stat-red" : "stat-green", sub: `Triple riding: ${data.triple_riding_total} • No helmet: ${data.no_helmet_total}` },
          { key: "stat_peak_hour", val: `${String(data.peak_risk_hour).padStart(2, "0")}:00`, cls: "stat-amber", sub: "Highest network risk window" }
        ];

        cards.forEach((c) => {
          const card = el("div", "stat-card tilt-3d " + c.cls);
          const lbl = el("div", "item-meta", i18n.t(c.key));
          lbl.setAttribute("data-i18n", c.key);
          card.appendChild(lbl);
          const numEl = el("div", "stat-number", c.val);
          card.appendChild(numEl);
          if (typeof c.val === "number") animateNumber(numEl, c.val, 0, "");
          if (c.sub) card.appendChild(el("div", "item-meta mono", c.sub));
          statGrid.appendChild(card);
        });
        bind3DTilt(statGrid);

        clearEl(top10List);
        (data.top_junctions || []).forEach((item) => {
          const row = el("div", "rank-row");
          row.appendChild(el("div", "rank-num", String(item.rank).padStart(2, "0")));

          const corridor = el("div", "rank-corridor");
          corridor.appendChild(el("div", "item-title", item.name));
          corridor.appendChild(el("div", "item-meta", item.city));
          row.appendChild(corridor);

          const roadWrap = el("div");
          roadWrap.appendChild(el("span", "road-chip", item.road_type));
          row.appendChild(roadWrap);

          const actionWrap = el("div");
          actionWrap.appendChild(el("span", "action-tag", item.recommended_action));
          row.appendChild(actionWrap);

          const badgeWrap = el("div");
          badgeWrap.appendChild(el("span", riskBadgeClass(item.risk_level), `${item.risk_score}/100`));
          row.appendChild(badgeWrap);

          top10List.appendChild(row);
        });

        clearEl(hourlyChart);
        (data.hourly_risk || []).forEach((pt, idx) => {
          const col = el("div", "hour-col");
          col.appendChild(el("div", "hour-val", pt.risk_score));
          const wrap = el("div", "hour-bar-wrap");
          const bar = el("div", "hour-bar bar-" + pt.risk_level.toLowerCase());
          bar.style.height = "6%";
          bar.title = `${pt.label}: ${pt.risk_score}/100 (${pt.risk_level})`;
          wrap.appendChild(bar);
          col.appendChild(wrap);
          col.appendChild(el("div", "hour-lbl", String(pt.hour).padStart(2, "0")));
          hourlyChart.appendChild(col);
          // Staggered 3D motion-graphic rise
          setTimeout(() => {
            bar.style.height = `${Math.max(6, pt.risk_score)}%`;
          }, 30 + idx * 24);
        });

        clearEl(actionsList);
        const totalHotspots = Math.max(1, data.total_hotspots || 1);
        (data.recommended_actions || []).forEach((act) => {
          const card = el("div", "action-bar-item tilt-3d");
          const row = el("div", "item-card-row");
          row.appendChild(el("span", "action-tag", act.action));
          const pct = Math.round((act.count / totalHotspots) * 100);
          row.appendChild(el("span", "item-meta mono", `${act.count} hotspots (${pct}%)`));
          card.appendChild(row);

          const track = el("div", "action-bar-track");
          const fill = el("div", "action-bar-fill");
          fill.style.width = "0%";
          track.appendChild(fill);
          card.appendChild(track);
          actionsList.appendChild(card);
          requestAnimationFrame(() => {
            fill.style.width = `${pct}%`;
          });
        });
        bind3DTilt(actionsList);
      } catch (err) {
        clearEl(statGrid);
        statGrid.appendChild(el("div", "alert-banner alert-high", err.message));
      }
    }

    loadDashboard();
  }

  document.addEventListener("DOMContentLoaded", () => {
    wireHeaderControls();
    bind3DTilt(document);
    initHeroCountups();
    initHomePage();
    initRoutePage();
    initDetectPage();
    initDashboardPage();
  });
})();
