/* SafeRide Bilingual Dictionary (English / Tamil) */
(function () {
  const I18N = {
    en: {
      brand_sub: "Tamil Nadu Road Safety Prototype",
      nav_map: "Risk Map",
      nav_route: "Route Check",
      nav_detect: "Violation AI",
      nav_dashboard: "Dashboard",
      mode_two_wheeler: "Two-Wheeler",
      mode_pedestrian: "Pedestrian",
      synthetic_notice: "Prototype Notice: Risk model trained on 5,000 synthetic Tamil Nadu records (Coimbatore, Pollachi, Tiruppur, Salem). Not official police data.",
      hero_kicker: "Protecting Two-Wheeler Riders & Pedestrians",
      hero_title: "Real-Time Risk Alerts & Safe Corridors Across Western Tamil Nadu",
      hero_subtitle: "Predicting high-risk stretches by time, lighting, weather, and road type — plus automated violation detection and authority action planning.",
      kpi_tw_label: "of road deaths in India were two-wheeler occupants",
      kpi_ped_label: "of road deaths in India were pedestrians",
      kpi_age_label: "of victims were aged 18–45 years",
      hero_source: "Source: MoRTH road accident report 2024",
      map_title: "Tamil Nadu Corridor Risk Map",
      city_all: "All Cities",
      lbl_hour: "Hour (0-23)",
      lbl_weather: "Weather",
      weather_clear: "Clear",
      weather_rain: "Rain",
      weather_fog: "Fog",
      legend_low: "Low Risk (0-37)",
      legend_med: "Medium Risk (38-67)",
      legend_high: "High Risk (68-100)",
      quick_title: "Point Risk Predictor & Live Alert",
      lbl_lat: "Latitude",
      lbl_lon: "Longitude",
      lbl_road: "Road Type",
      road_urban: "Urban",
      road_highway: "Highway",
      road_rural: "Rural",
      lbl_lighting: "Lighting",
      light_day: "Daylight",
      light_lit: "Night (Lit)",
      light_unlit: "Night (Unlit)",
      lbl_junction: "Near Junction",
      yes: "Yes",
      no: "No",
      btn_predict: "Predict Risk Score",
      spot_hint: "Click any colored hotspot on the map to inspect its risk factors, recommended authority action, and rider/pedestrian alert.",
      route_title: "Check My Route Safety",
      route_subtitle: "Click twice on the map (Start then End) or select a Tamil Nadu corridor preset to inspect hotspots within 300 m.",
      lbl_preset: "Corridor Preset",
      btn_check_route: "Check Route Risk",
      btn_sim_ride: "Simulate Ride",
      btn_stop_sim: "Stop Simulation",
      btn_clear_route: "Clear Points",
      safety_score_title: "Trip Safety Score",
      route_tips_title: "Safety Tips for This Trip",
      route_spots_title: "High-Risk Spots Along Route (~300 m)",
      sim_idle: "Press 'Simulate Ride' after checking a route to preview live hotspot alerts.",
      sim_clear: "Route clear ahead — maintain safe speed and stay alert.",
      sim_alert_prefix: "LIVE HOTSPOT ALERT",
      detect_title: "Traffic Violation Detection (YOLOv8n)",
      detect_subtitle: "Upload a traffic photo or short video (up to ~30 seconds) to detect motorcycles, riders, triple riding, and helmet demo estimates.",
      detect_btn: "Analyze Footage",
      detect_disclaimer: "Limitation Notice: YOLOv8n COCO detects motorcycles and people accurately, but has no native helmet class. Unless models/helmet.pt is provided, helmet checks use a head-region heuristic labeled 'demo estimate'.",
      dash_title: "Authority Action Dashboard",
      dash_subtitle: "Prioritized junctions, 24-hour risk profile, and recorded violation counts across Coimbatore, Pollachi, Tiruppur, and Salem.",
      stat_hotspots: "Total Hotspots",
      stat_high_risk: "High-Risk Junctions (8 PM)",
      stat_violations: "Violations Logged",
      stat_peak_hour: "Peak Risk Hour",
      top10_title: "Top 10 Riskiest Junctions & Recommended Actions",
      hourly_title: "24-Hour Network Risk Profile",
      actions_title: "Recommended Authority Interventions",
      alert_tw_unlit: "Wear a helmet, low visibility ahead on unlit stretch — switch to low beam.",
      alert_tw_highway: "Wear a helmet, high-speed highway merge ahead — keep left and slow down.",
      alert_tw_junction: "Wear a helmet, slow down approaching junction and watch for cross-traffic.",
      alert_tw_default: "Wear a fastened ISI helmet and maintain safe braking distance.",
      alert_ped_unlit: "Unlit crossing ahead, wear reflective clothing and carry a visible light.",
      alert_ped_highway: "High-speed highway edge ahead; cross only at marked pedestrian points.",
      alert_ped_junction: "High-conflict junction ahead; check turning two-wheelers before crossing.",
      alert_ped_default: "Walk facing oncoming traffic on the shoulder and stay alert at turns."
    },
    ta: {
      brand_sub: "தமிழ்நாடு சாலை பாதுகாப்பு முன்மாதிரி",
      nav_map: "ஆபத்து வரைபடம்",
      nav_route: "பாதை சோதனை",
      nav_detect: "விதிமீறல் AI",
      nav_dashboard: "கட்டுப்பாட்டு பலகை",
      mode_two_wheeler: "இருசக்கர வாகனம்",
      mode_pedestrian: "பாதசாரி",
      synthetic_notice: "முன்மாதிரி அறிவிப்பு: கோவை, பொள்ளாச்சி, திருப்பூர், சேலம் பகுதிகளுக்கான 5,000 செயற்கை தரவுகளில் பயிற்சி பெற்ற மாதிரி. இது அதிகாரப்பூர்வ காவல் தரவு அல்ல.",
      hero_kicker: "இருசக்கர வாகன ஓட்டிகள் & பாதசாரிகள் பாதுகாப்பு",
      hero_title: "மேற்கு தமிழ்நாட்டில் நேரடி சாலை ஆபத்து எச்சரிக்கை",
      hero_subtitle: "நேரம், வெளிச்சம், வானிலை மற்றும் சாலை வகையைப் பொறுத்து ஆபத்தான இடங்களை கணித்து எச்சரிக்கிறது.",
      kpi_tw_label: "இந்திய சாலை விபத்து உயிரிழப்புகளில் இருசக்கர வாகன ஓட்டிகள்",
      kpi_ped_label: "இந்திய சாலை விபத்து உயிரிழப்புகளில் பாதசாரிகள்",
      kpi_age_label: "உயிரிழந்தவர்களில் 18–45 வயதினர்",
      hero_source: "ஆதாரம்: MoRTH சாலை விபத்து அறிக்கை 2024",
      map_title: "தமிழ்நாடு சாலை ஆபத்து வரைபடம்",
      city_all: "அனைத்து நகரங்கள்",
      lbl_hour: "நேரம் (0-23)",
      lbl_weather: "வானிலை",
      weather_clear: "தெளிவு",
      weather_rain: "மழை",
      weather_fog: "பனிமூட்டம்",
      legend_low: "குறைந்த ஆபத்து (0-37)",
      legend_med: "நடுத்தர ஆபத்து (38-67)",
      legend_high: "அதிக ஆபத்து (68-100)",
      quick_title: "இட ஆபத்து கணிப்பு & நேரடி எச்சரிக்கை",
      lbl_lat: "அட்சரேகை",
      lbl_lon: "தீர்க்கரேகை",
      lbl_road: "சாலை வகை",
      road_urban: "நகர்ப்புறம்",
      road_highway: "நெடுஞ்சாலை",
      road_rural: "கிராமப்புறம்",
      lbl_lighting: "வெளிச்சம்",
      light_day: "பகல்",
      light_lit: "இரவு (விளக்கு)",
      light_unlit: "இரவு (விளக்கு இல்லை)",
      lbl_junction: "சந்திப்பு அருகில்",
      yes: "ஆம்",
      no: "இல்லை",
      btn_predict: "ஆபத்து மதிப்பெண் கணிக்க",
      spot_hint: "வரைபடத்தில் உள்ள வட்டங்களைத் தொட்டு ஆபத்து காரணிகள், எச்சரிக்கை மற்றும் பரிந்துரைக்கப்பட்ட நடவடிக்கையைப் பார்க்கவும்.",
      route_title: "என் பயணப் பாதை பாதுகாப்பு",
      route_subtitle: "வரைபடத்தில் தொடக்க மற்றும் முடிவு புள்ளிகளைத் தேர்வு செய்யவும் அல்லது தமிழ்நாடு வழித்தடத்தைத் தேர்ந்தெடுக்கவும் (300 மீ ஆபத்து பகுப்பாய்வு).",
      lbl_preset: "முன்னமைவு வழித்தடம்",
      btn_check_route: "பாதை ஆபத்தை சோதி",
      btn_sim_ride: "பயணத்தை ஒத்திகை பார்",
      btn_stop_sim: "ஒத்திகையை நிறுத்து",
      btn_clear_route: "புள்ளிகளை அழி",
      safety_score_title: "பயண பாதுகாப்பு மதிப்பெண்",
      route_tips_title: "இந்த பயணத்திற்கான பாதுகாப்பு குறிப்புகள்",
      route_spots_title: "பாதையில் உள்ள ஆபத்தான இடங்கள் (~300 மீ)",
      sim_idle: "பாதையை சோதித்த பிறகு 'பயணத்தை ஒத்திகை பார்' பொத்தானை அழுத்தவும்.",
      sim_clear: "முன்னால் பாதை பாதுகாப்பாக உள்ளது — கவனத்துடன் செல்லவும்.",
      sim_alert_prefix: "நேரடி ஆபத்து எச்சரிக்கை",
      detect_title: "போக்குவரத்து விதிமீறல் கண்டறிதல் (YOLOv8n)",
      detect_subtitle: "படம் அல்லது குறுகிய வீடியோவை (30 வினாடி வரை) பதிவேற்றி மூன்று பேர் பயணம் மற்றும் தலைக்கவச மதிப்பீட்டைக் காண்க.",
      detect_btn: "காட்சியை பகுப்பாய்வு செய்",
      detect_disclaimer: "வரம்பு அறிவிப்பு: YOLOv8n COCO மனிதர்கள் மற்றும் இருசக்கர வாகனங்களை துல்லியமாக கண்டறியும்; models/helmet.pt இல்லாத நிலையில் தலைக்கவச சோதனை 'demo estimate' ஆகக் காட்டப்படும்.",
      dash_title: "அதிகாரிகள் நடவடிக்கை பலகை",
      dash_subtitle: "கோவை, பொள்ளாச்சி, திருப்பூர், சேலம் பகுதிகளின் முக்கிய ஆபத்து சந்திப்புகள் மற்றும் விதிமீறல் எண்ணிக்கை.",
      stat_hotspots: "மொத்த இடங்கள்",
      stat_high_risk: "அதிக ஆபத்து சந்திப்புகள் (8 PM)",
      stat_violations: "பதிவான விதிமீறல்கள்",
      stat_peak_hour: "உச்ச ஆபத்து நேரம்",
      top10_title: "முதல் 10 ஆபத்தான சந்திப்புகள் & நடவடிக்கைகள்",
      hourly_title: "24 மணி நேர ஆபத்து வரைபடம்",
      actions_title: "பரிந்துரைக்கப்பட்ட நடவடிக்கைகள்",
      alert_tw_unlit: "தலைக்கவசம் அணியுங்கள், இருட்டான சாலையில் பார்வை குறைவு — வேகத்தைக் குறைக்கவும்.",
      alert_tw_highway: "தலைக்கவசம் அணியுங்கள், நெடுஞ்சாலை சந்திப்பு முன்னால் உள்ளது — இடது பக்கம் செல்லவும்.",
      alert_tw_junction: "தலைக்கவசம் அணியுங்கள், சந்திப்பு அருகே வேகத்தைக் குறைத்து கவனிக்கவும்.",
      alert_tw_default: "ISI தலைக்கவசம் அணிந்து பாதுகாப்பான இடைவெளியில் செல்லவும்.",
      alert_ped_unlit: "விளக்கில்லாத சாலை கடப்பு முன்னால் உள்ளது; ஒளிரும் உடை அணியுங்கள்.",
      alert_ped_highway: "வேகமான நெடுஞ்சாலை ஓரம்; குறிக்கப்பட்ட பாதசாரி கடப்பில் மட்டுமே கடக்கவும்.",
      alert_ped_junction: "அதிக போக்குவரத்து சந்திப்பு; திரும்பும் இருசக்கர வாகனங்களைக் கவனித்து கடக்கவும்.",
      alert_ped_default: "எதிரே வரும் வாகனங்களைப் பார்த்தபடி சாலையோரத்தில் நடக்கவும்."
    }
  };

  window.SafeRideI18n = {
    getLang: function () {
      return localStorage.getItem("saferide_lang") || "en";
    },
    setLang: function (lang) {
      localStorage.setItem("saferide_lang", lang === "ta" ? "ta" : "en");
      this.applyTranslations();
    },
    t: function (key) {
      const lang = this.getLang();
      return (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
    },
    translateAlert: function (mode, lighting, roadType, nearJunction, spotName) {
      let key;
      if (mode === "pedestrian") {
        if (lighting === "night_unlit") key = "alert_ped_unlit";
        else if (roadType === "highway") key = "alert_ped_highway";
        else if (nearJunction) key = "alert_ped_junction";
        else key = "alert_ped_default";
      } else {
        if (lighting === "night_unlit") key = "alert_tw_unlit";
        else if (roadType === "highway") key = "alert_tw_highway";
        else if (nearJunction) key = "alert_tw_junction";
        else key = "alert_tw_default";
      }
      const msg = this.t(key);
      return spotName ? spotName + ": " + msg : msg;
    },
    applyTranslations: function () {
      const els = document.querySelectorAll("[data-i18n]");
      els.forEach((el) => {
        const key = el.getAttribute("data-i18n");
        if (key) el.textContent = this.t(key);
      });
      document.dispatchEvent(new CustomEvent("saferide:langchange", { detail: { lang: this.getLang() } }));
    }
  };
})();
