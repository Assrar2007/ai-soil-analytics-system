/* Interface translation for the farmer-facing screens.

   Scope, stated plainly: the navigation, the advisory screens and the words a
   farmer acts on (crops, deficiencies, fertiliser products, severity) are
   translated. The record-keeping forms, the developer-facing pages and the API
   documentation are English only. A missing key falls back to English rather
   than showing a blank or a key name, and `untranslatedCount()` reports how
   many keys each language is still missing so the gap is measurable instead of
   hidden.

   Translations were written for this project. They are not machine output, but
   they have not been reviewed by a native-speaking agronomist, and the app says
   so on the language screen. */
"use strict";

const LANGUAGES = [
  { code: "en", label: "English", native: "English" },
  { code: "hi", label: "Hindi", native: "हिन्दी" },
  { code: "kn", label: "Kannada", native: "ಕನ್ನಡ" },
  { code: "ta", label: "Tamil", native: "தமிழ்" },
];

const STRINGS = {
  en: {
    "nav.dashboard": "Dashboard",
    "nav.farms": "My farms",
    "nav.test": "New soil test",
    "nav.upload": "Upload soil image",
    "nav.history": "History",
    "nav.advisory": "Crop advisory",
    "nav.trends": "Trends",
    "nav.settings": "Settings",
    "nav.logout": "Log out",

    "act.save": "Save",
    "act.cancel": "Cancel",
    "act.delete": "Delete",
    "act.back": "Back",
    "act.download": "Download PDF",
    "act.listen": "Listen",
    "act.stop": "Stop",
    "act.retry": "Try again",
    "act.analyse": "Analyse this soil test",

    "adv.title": "Crop advisory",
    "adv.soil_health": "Soil health score",
    "adv.deficiency": "Likely deficiency",
    "adv.recommended_crops": "Recommended crops",
    "adv.fertiliser": "Fertiliser plan",
    "adv.schedule": "Application schedule",
    "adv.improvement": "Soil improvement",
    "adv.no_data": "No soil test selected.",
    "adv.suitability": "Suitability",
    "adv.why": "Why this crop",
    "adv.per_acre": "per acre",
    "adv.basal": "At sowing (basal)",
    "adv.top1": "First top dressing",
    "adv.top2": "Second top dressing",

    "def.healthy": "Balanced",
    "def.nitrogen_deficient": "Low nitrogen",
    "def.phosphorus_deficient": "Low phosphorus",
    "def.potassium_deficient": "Low potassium",
    "def.ph_imbalance": "pH out of range",
    "def.multiple_deficiency": "Several nutrients low",

    "sev.high": "Needs attention now",
    "sev.medium": "Watch this",
    "sev.low": "Minor",

    "m.nitrogen": "Nitrogen (N)",
    "m.phosphorus": "Phosphorus (P)",
    "m.potassium": "Potassium (K)",
    "m.ph": "pH",
    "m.organic_matter": "Organic matter",
    "m.moisture": "Moisture",

    "prod.urea": "Urea",
    "prod.dap": "DAP",
    "prod.mop": "Muriate of potash (MOP)",

    "trend.title": "Trends over time",
    "trend.rising": "Rising",
    "trend.falling": "Falling",
    "trend.steady": "Steady",
    "trend.improving": "Improving",
    "trend.worsening": "Getting worse",
    "trend.not_enough": "At least two soil tests are needed to show a trend.",

    "warn.not_measured": "These figures come from the soil test values you entered, not from the photograph. Nutrient levels cannot be measured from a photograph.",
    "warn.not_trained": "The soil-type model has no trained weights in this build, so no soil type is predicted.",
    "warn.rules": "This advice comes from published nutrient ranges and arithmetic, not from a model trained on field trial results. Confirm with your local agriculture officer before applying.",

    "lang.title": "Language",
    "lang.choose": "Choose the language for the advisory screens",
    "lang.partial": "Interface translation covers the advisory screens. Forms and the API documentation remain in English.",
    "lang.unreviewed": "Translations were written for this project and have not been reviewed by a native-speaking agronomist.",
    "lang.missing": "keys still fall back to English",

    "voice.title": "Read advice aloud",
    "voice.unsupported": "This browser cannot read text aloud.",
    "voice.loading": "Preparing audio…",
    "voice.falling_back": "Using the browser voice instead.",
    "voice.engine_sarvam": "Spoken by Sarvam AI",
    "voice.engine_browser": "Spoken by your browser",
    "voice.no_voice": "No installed voice was found for this language, so the advice cannot be read aloud. The text above is complete.",

    "pwa.title": "Install on this device",
    "offline.bar": "You are offline. Saved soil records cannot be loaded.",
  },

  hi: {
    "nav.dashboard": "डैशबोर्ड",
    "nav.farms": "मेरे खेत",
    "nav.test": "नई मृदा जाँच",
    "nav.upload": "मिट्टी की फ़ोटो भेजें",
    "nav.history": "इतिहास",
    "nav.advisory": "फ़सल सलाह",
    "nav.trends": "रुझान",
    "nav.settings": "सेटिंग्स",
    "nav.logout": "लॉग आउट",

    "act.save": "सहेजें",
    "act.cancel": "रद्द करें",
    "act.delete": "हटाएँ",
    "act.back": "वापस",
    "act.download": "पीडीएफ़ डाउनलोड करें",
    "act.listen": "सुनें",
    "act.stop": "रोकें",
    "act.retry": "फिर कोशिश करें",
    "act.analyse": "इस मृदा जाँच का विश्लेषण करें",

    "adv.title": "फ़सल सलाह",
    "adv.soil_health": "मृदा स्वास्थ्य अंक",
    "adv.deficiency": "संभावित कमी",
    "adv.recommended_crops": "सुझाई गई फ़सलें",
    "adv.fertiliser": "उर्वरक योजना",
    "adv.schedule": "डालने का समय",
    "adv.improvement": "मृदा सुधार",
    "adv.no_data": "कोई मृदा जाँच नहीं चुनी गई।",
    "adv.suitability": "उपयुक्तता",
    "adv.why": "यह फ़सल क्यों",
    "adv.per_acre": "प्रति एकड़",
    "adv.basal": "बुवाई के समय (आधारीय)",
    "adv.top1": "पहली ऊपरी खुराक",
    "adv.top2": "दूसरी ऊपरी खुराक",

    "def.healthy": "संतुलित",
    "def.nitrogen_deficient": "नाइट्रोजन कम",
    "def.phosphorus_deficient": "फ़ॉस्फ़ोरस कम",
    "def.potassium_deficient": "पोटैशियम कम",
    "def.ph_imbalance": "pH सीमा से बाहर",
    "def.multiple_deficiency": "कई पोषक तत्व कम",

    "sev.high": "अभी ध्यान दें",
    "sev.medium": "निगरानी रखें",
    "sev.low": "मामूली",

    "m.nitrogen": "नाइट्रोजन (N)",
    "m.phosphorus": "फ़ॉस्फ़ोरस (P)",
    "m.potassium": "पोटैशियम (K)",
    "m.ph": "pH",
    "m.organic_matter": "जैविक पदार्थ",
    "m.moisture": "नमी",

    "prod.urea": "यूरिया",
    "prod.dap": "डीएपी",
    "prod.mop": "म्यूरेट ऑफ़ पोटाश (MOP)",

    "trend.title": "समय के साथ रुझान",
    "trend.rising": "बढ़ रहा है",
    "trend.falling": "घट रहा है",
    "trend.steady": "स्थिर",
    "trend.improving": "सुधार हो रहा है",
    "trend.worsening": "बिगड़ रहा है",
    "trend.not_enough": "रुझान दिखाने के लिए कम से कम दो मृदा जाँच चाहिए।",

    "warn.not_measured": "ये आँकड़े आपके द्वारा दर्ज मृदा जाँच मानों से आए हैं, फ़ोटो से नहीं। फ़ोटो से पोषक तत्वों का स्तर नहीं मापा जा सकता।",
    "warn.not_trained": "इस संस्करण में मृदा-प्रकार मॉडल के प्रशिक्षित भार नहीं हैं, इसलिए कोई मृदा प्रकार नहीं बताया गया।",
    "warn.rules": "यह सलाह प्रकाशित पोषक सीमाओं और गणना से बनी है, किसी खेत-परीक्षण पर प्रशिक्षित मॉडल से नहीं। डालने से पहले अपने कृषि अधिकारी से पुष्टि करें।",

    "lang.title": "भाषा",
    "lang.choose": "सलाह स्क्रीन के लिए भाषा चुनें",
    "lang.partial": "अनुवाद सलाह स्क्रीन तक सीमित है। फ़ॉर्म और API दस्तावेज़ अंग्रेज़ी में ही रहेंगे।",
    "lang.unreviewed": "अनुवाद इस परियोजना के लिए लिखे गए हैं और किसी मातृभाषी कृषि विशेषज्ञ द्वारा जाँचे नहीं गए हैं।",
    "lang.missing": "शब्द अब भी अंग्रेज़ी में दिखेंगे",

    "voice.title": "सलाह सुनें",
    "voice.unsupported": "यह ब्राउज़र पाठ नहीं पढ़ सकता।",
    "voice.loading": "ऑडियो तैयार हो रहा है…",
    "voice.falling_back": "इसके बजाय ब्राउज़र की आवाज़ का उपयोग किया जा रहा है।",
    "voice.engine_sarvam": "सर्वम् एआई द्वारा बोला गया",
    "voice.engine_browser": "आपके ब्राउज़र द्वारा बोला गया",
    "voice.no_voice": "इस भाषा के लिए कोई आवाज़ नहीं मिली, इसलिए सलाह पढ़ी नहीं जा सकती। ऊपर का पाठ पूरा है।",

    "pwa.title": "इस डिवाइस पर इंस्टॉल करें",
    "offline.bar": "आप ऑफ़लाइन हैं। सहेजे गए मृदा रिकॉर्ड नहीं खुलेंगे।",
  },

  kn: {
    "nav.dashboard": "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    "nav.farms": "ನನ್ನ ಹೊಲಗಳು",
    "nav.test": "ಹೊಸ ಮಣ್ಣು ಪರೀಕ್ಷೆ",
    "nav.upload": "ಮಣ್ಣಿನ ಫೋಟೋ ಕಳುಹಿಸಿ",
    "nav.history": "ಇತಿಹಾಸ",
    "nav.advisory": "ಬೆಳೆ ಸಲಹೆ",
    "nav.trends": "ಪ್ರವೃತ್ತಿಗಳು",
    "nav.settings": "ಸೆಟ್ಟಿಂಗ್‌ಗಳು",
    "nav.logout": "ಲಾಗ್ ಔಟ್",

    "act.save": "ಉಳಿಸಿ",
    "act.cancel": "ರದ್ದುಮಾಡಿ",
    "act.delete": "ಅಳಿಸಿ",
    "act.back": "ಹಿಂದೆ",
    "act.download": "ಪಿಡಿಎಫ್ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ",
    "act.listen": "ಕೇಳಿ",
    "act.stop": "ನಿಲ್ಲಿಸಿ",
    "act.retry": "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
    "act.analyse": "ಈ ಮಣ್ಣು ಪರೀಕ್ಷೆಯನ್ನು ವಿಶ್ಲೇಷಿಸಿ",

    "adv.title": "ಬೆಳೆ ಸಲಹೆ",
    "adv.soil_health": "ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಅಂಕ",
    "adv.deficiency": "ಸಂಭವನೀಯ ಕೊರತೆ",
    "adv.recommended_crops": "ಶಿಫಾರಸು ಮಾಡಿದ ಬೆಳೆಗಳು",
    "adv.fertiliser": "ಗೊಬ್ಬರ ಯೋಜನೆ",
    "adv.schedule": "ಹಾಕುವ ವೇಳಾಪಟ್ಟಿ",
    "adv.improvement": "ಮಣ್ಣಿನ ಸುಧಾರಣೆ",
    "adv.no_data": "ಯಾವ ಮಣ್ಣು ಪರೀಕ್ಷೆಯನ್ನೂ ಆಯ್ಕೆ ಮಾಡಿಲ್ಲ.",
    "adv.suitability": "ಸೂಕ್ತತೆ",
    "adv.why": "ಈ ಬೆಳೆ ಏಕೆ",
    "adv.per_acre": "ಪ್ರತಿ ಎಕರೆಗೆ",
    "adv.basal": "ಬಿತ್ತನೆ ಸಮಯದಲ್ಲಿ (ಮೂಲ)",
    "adv.top1": "ಮೊದಲ ಮೇಲುಗೊಬ್ಬರ",
    "adv.top2": "ಎರಡನೇ ಮೇಲುಗೊಬ್ಬರ",

    "def.healthy": "ಸಮತೋಲಿತ",
    "def.nitrogen_deficient": "ಸಾರಜನಕ ಕಡಿಮೆ",
    "def.phosphorus_deficient": "ರಂಜಕ ಕಡಿಮೆ",
    "def.potassium_deficient": "ಪೊಟ್ಯಾಸಿಯಂ ಕಡಿಮೆ",
    "def.ph_imbalance": "pH ಮಿತಿಯ ಹೊರಗೆ",
    "def.multiple_deficiency": "ಹಲವು ಪೋಷಕಾಂಶಗಳು ಕಡಿಮೆ",

    "sev.high": "ಈಗಲೇ ಗಮನ ಕೊಡಿ",
    "sev.medium": "ಗಮನಿಸುತ್ತಿರಿ",
    "sev.low": "ಸಣ್ಣದು",

    "m.nitrogen": "ಸಾರಜನಕ (N)",
    "m.phosphorus": "ರಂಜಕ (P)",
    "m.potassium": "ಪೊಟ್ಯಾಸಿಯಂ (K)",
    "m.ph": "pH",
    "m.organic_matter": "ಸಾವಯವ ಪದಾರ್ಥ",
    "m.moisture": "ತೇವಾಂಶ",

    "prod.urea": "ಯೂರಿಯಾ",
    "prod.dap": "ಡಿಎಪಿ",
    "prod.mop": "ಮ್ಯೂರಿಯೇಟ್ ಆಫ್ ಪೊಟ್ಯಾಶ್ (MOP)",

    "trend.title": "ಕಾಲಾನಂತರದ ಪ್ರವೃತ್ತಿಗಳು",
    "trend.rising": "ಏರುತ್ತಿದೆ",
    "trend.falling": "ಇಳಿಯುತ್ತಿದೆ",
    "trend.steady": "ಸ್ಥಿರ",
    "trend.improving": "ಸುಧಾರಿಸುತ್ತಿದೆ",
    "trend.worsening": "ಹದಗೆಡುತ್ತಿದೆ",
    "trend.not_enough": "ಪ್ರವೃತ್ತಿ ತೋರಿಸಲು ಕನಿಷ್ಠ ಎರಡು ಮಣ್ಣು ಪರೀಕ್ಷೆಗಳು ಬೇಕು.",

    "warn.not_measured": "ಈ ಅಂಕಿಅಂಶಗಳು ನೀವು ನಮೂದಿಸಿದ ಮಣ್ಣು ಪರೀಕ್ಷೆಯ ಮೌಲ್ಯಗಳಿಂದ ಬಂದಿವೆ, ಫೋಟೋದಿಂದ ಅಲ್ಲ. ಫೋಟೋದಿಂದ ಪೋಷಕಾಂಶಗಳ ಪ್ರಮಾಣ ಅಳೆಯಲು ಸಾಧ್ಯವಿಲ್ಲ.",
    "warn.not_trained": "ಈ ಆವೃತ್ತಿಯಲ್ಲಿ ಮಣ್ಣಿನ ಪ್ರಕಾರದ ಮಾದರಿಗೆ ತರಬೇತಿ ಪಡೆದ ತೂಕಗಳಿಲ್ಲ, ಆದ್ದರಿಂದ ಮಣ್ಣಿನ ಪ್ರಕಾರವನ್ನು ಊಹಿಸಿಲ್ಲ.",
    "warn.rules": "ಈ ಸಲಹೆ ಪ್ರಕಟಿತ ಪೋಷಕಾಂಶ ಮಿತಿಗಳು ಮತ್ತು ಲೆಕ್ಕಾಚಾರದಿಂದ ಬಂದಿದೆ, ಕ್ಷೇತ್ರ ಪ್ರಯೋಗಗಳ ಮೇಲೆ ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯಿಂದ ಅಲ್ಲ. ಹಾಕುವ ಮೊದಲು ನಿಮ್ಮ ಕೃಷಿ ಅಧಿಕಾರಿಯೊಂದಿಗೆ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",

    "lang.title": "ಭಾಷೆ",
    "lang.choose": "ಸಲಹೆ ಪರದೆಗಳಿಗೆ ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ",
    "lang.partial": "ಅನುವಾದವು ಸಲಹೆ ಪರದೆಗಳಿಗೆ ಸೀಮಿತವಾಗಿದೆ. ಫಾರ್ಮ್‌ಗಳು ಮತ್ತು API ದಾಖಲೆಗಳು ಇಂಗ್ಲಿಷ್‌ನಲ್ಲೇ ಇರುತ್ತವೆ.",
    "lang.unreviewed": "ಅನುವಾದಗಳನ್ನು ಈ ಯೋಜನೆಗಾಗಿ ಬರೆಯಲಾಗಿದೆ ಮತ್ತು ಮಾತೃಭಾಷಿಕ ಕೃಷಿ ತಜ್ಞರಿಂದ ಪರಿಶೀಲಿಸಲಾಗಿಲ್ಲ.",
    "lang.missing": "ಪದಗಳು ಇನ್ನೂ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಕಾಣಿಸುತ್ತವೆ",

    "voice.title": "ಸಲಹೆಯನ್ನು ಕೇಳಿ",
    "voice.unsupported": "ಈ ಬ್ರೌಸರ್ ಪಠ್ಯವನ್ನು ಓದಲು ಸಾಧ್ಯವಿಲ್ಲ.",
    "voice.loading": "ಧ್ವನಿ ಸಿದ್ಧವಾಗುತ್ತಿದೆ…",
    "voice.falling_back": "ಬದಲಿಗೆ ಬ್ರೌಸರ್ ಧ್ವನಿಯನ್ನು ಬಳಸಲಾಗುತ್ತಿದೆ.",
    "voice.engine_sarvam": "ಸರ್ವಂ ಎಐ ಮೂಲಕ ಹೇಳಲಾಗಿದೆ",
    "voice.engine_browser": "ನಿಮ್ಮ ಬ್ರೌಸರ್ ಮೂಲಕ ಹೇಳಲಾಗಿದೆ",
    "voice.no_voice": "ಈ ಭಾಷೆಗೆ ಯಾವುದೇ ಧ್ವನಿ ಸಿಗಲಿಲ್ಲ, ಆದ್ದರಿಂದ ಸಲಹೆಯನ್ನು ಓದಲು ಸಾಧ್ಯವಿಲ್ಲ. ಮೇಲಿನ ಪಠ್ಯ ಪೂರ್ಣವಾಗಿದೆ.",

    "pwa.title": "ಈ ಸಾಧನದಲ್ಲಿ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಿ",
    "offline.bar": "ನೀವು ಆಫ್‌ಲೈನ್‌ನಲ್ಲಿದ್ದೀರಿ. ಉಳಿಸಿದ ಮಣ್ಣಿನ ದಾಖಲೆಗಳು ತೆರೆಯುವುದಿಲ್ಲ.",
  },

  ta: {
    "nav.dashboard": "டாஷ்போர்டு",
    "nav.farms": "என் நிலங்கள்",
    "nav.test": "புதிய மண் பரிசோதனை",
    "nav.upload": "மண் புகைப்படம் அனுப்பு",
    "nav.history": "வரலாறு",
    "nav.advisory": "பயிர் ஆலோசனை",
    "nav.trends": "போக்குகள்",
    "nav.settings": "அமைப்புகள்",
    "nav.logout": "வெளியேறு",

    "act.save": "சேமி",
    "act.cancel": "ரத்துசெய்",
    "act.delete": "நீக்கு",
    "act.back": "பின்செல்",
    "act.download": "PDF பதிவிறக்கு",
    "act.listen": "கேள்",
    "act.stop": "நிறுத்து",
    "act.retry": "மீண்டும் முயற்சி",
    "act.analyse": "இந்த மண் பரிசோதனையை ஆராய்",

    "adv.title": "பயிர் ஆலோசனை",
    "adv.soil_health": "மண் ஆரோக்கிய மதிப்பெண்",
    "adv.deficiency": "சாத்தியமான குறைபாடு",
    "adv.recommended_crops": "பரிந்துரைக்கப்பட்ட பயிர்கள்",
    "adv.fertiliser": "உர திட்டம்",
    "adv.schedule": "இடும் கால அட்டவணை",
    "adv.improvement": "மண் மேம்பாடு",
    "adv.no_data": "எந்த மண் பரிசோதனையும் தேர்ந்தெடுக்கப்படவில்லை.",
    "adv.suitability": "பொருத்தம்",
    "adv.why": "இந்தப் பயிர் ஏன்",
    "adv.per_acre": "ஒரு ஏக்கருக்கு",
    "adv.basal": "விதைக்கும் போது (அடியுரம்)",
    "adv.top1": "முதல் மேலுரம்",
    "adv.top2": "இரண்டாம் மேலுரம்",

    "def.healthy": "சமநிலை",
    "def.nitrogen_deficient": "தழைச்சத்து குறைவு",
    "def.phosphorus_deficient": "மணிச்சத்து குறைவு",
    "def.potassium_deficient": "சாம்பல் சத்து குறைவு",
    "def.ph_imbalance": "pH வரம்புக்கு வெளியே",
    "def.multiple_deficiency": "பல சத்துக்கள் குறைவு",

    "sev.high": "இப்போதே கவனியுங்கள்",
    "sev.medium": "கவனித்து வாருங்கள்",
    "sev.low": "சிறியது",

    "m.nitrogen": "தழைச்சத்து (N)",
    "m.phosphorus": "மணிச்சத்து (P)",
    "m.potassium": "சாம்பல் சத்து (K)",
    "m.ph": "pH",
    "m.organic_matter": "கரிமப் பொருள்",
    "m.moisture": "ஈரப்பதம்",

    "prod.urea": "யூரியா",
    "prod.dap": "டிஏபி",
    "prod.mop": "மியூரியேட் ஆஃப் பொட்டாஷ் (MOP)",

    "trend.title": "காலப்போக்கில் போக்குகள்",
    "trend.rising": "உயர்கிறது",
    "trend.falling": "குறைகிறது",
    "trend.steady": "நிலையானது",
    "trend.improving": "மேம்படுகிறது",
    "trend.worsening": "மோசமாகிறது",
    "trend.not_enough": "ஒரு போக்கைக் காட்ட குறைந்தது இரண்டு மண் பரிசோதனைகள் தேவை.",

    "warn.not_measured": "இந்த எண்கள் நீங்கள் பதிவு செய்த மண் பரிசோதனை மதிப்புகளிலிருந்து வந்தவை, புகைப்படத்திலிருந்து அல்ல. புகைப்படத்திலிருந்து சத்து அளவை அளக்க முடியாது.",
    "warn.not_trained": "இந்தப் பதிப்பில் மண் வகை மாதிரிக்குப் பயிற்சி பெற்ற எடைகள் இல்லை, எனவே மண் வகை கணிக்கப்படவில்லை.",
    "warn.rules": "இந்த ஆலோசனை வெளியிடப்பட்ட சத்து வரம்புகளிலிருந்தும் கணக்கிலிருந்தும் வந்தது, வயல் சோதனைகளில் பயிற்சி பெற்ற மாதிரியிலிருந்து அல்ல. இடுவதற்கு முன் உங்கள் வேளாண் அலுவலரிடம் உறுதிப்படுத்துங்கள்.",

    "lang.title": "மொழி",
    "lang.choose": "ஆலோசனைத் திரைகளுக்கான மொழியைத் தேர்ந்தெடுங்கள்",
    "lang.partial": "மொழிபெயர்ப்பு ஆலோசனைத் திரைகளுக்கு மட்டுமே. படிவங்களும் API ஆவணங்களும் ஆங்கிலத்திலேயே இருக்கும்.",
    "lang.unreviewed": "மொழிபெயர்ப்புகள் இந்தத் திட்டத்திற்காக எழுதப்பட்டவை, தாய்மொழி வேளாண் நிபுணரால் சரிபார்க்கப்படவில்லை.",
    "lang.missing": "சொற்கள் இன்னும் ஆங்கிலத்தில் காட்டப்படும்",

    "voice.title": "ஆலோசனையைக் கேளுங்கள்",
    "voice.unsupported": "இந்த உலாவி உரையை வாசிக்க முடியாது.",
    "voice.loading": "ஒலி தயாராகிறது…",
    "voice.falling_back": "அதற்குப் பதிலாக உலாவியின் குரல் பயன்படுத்தப்படுகிறது.",
    "voice.engine_sarvam": "சர்வம் ஏஐ மூலம் பேசப்பட்டது",
    "voice.engine_browser": "உங்கள் உலாவி மூலம் பேசப்பட்டது",
    "voice.no_voice": "இந்த மொழிக்கு எந்தக் குரலும் கிடைக்கவில்லை, எனவே ஆலோசனையை வாசிக்க முடியாது. மேலே உள்ள உரை முழுமையானது.",

    "pwa.title": "இந்தச் சாதனத்தில் நிறுவுங்கள்",
    "offline.bar": "நீங்கள் ஆஃப்லைனில் உள்ளீர்கள். சேமித்த மண் பதிவுகளைத் திறக்க முடியாது.",
  },
};

/* Crop names are kept apart from the interface strings: they come from the
   backend's crop table by key, and the list grows independently of the UI. */
const CROP_NAMES = {
  hi: { rice: "धान", wheat: "गेहूँ", maize: "मक्का", sorghum: "ज्वार", pearl_millet: "बाजरा",
        finger_millet: "रागी", chickpea: "चना", pigeonpea: "अरहर", groundnut: "मूँगफली",
        soybean: "सोयाबीन", cotton: "कपास", sugarcane: "गन्ना", potato: "आलू",
        tomato: "टमाटर", onion: "प्याज़", mustard: "सरसों" },
  kn: { rice: "ಭತ್ತ", wheat: "ಗೋಧಿ", maize: "ಮೆಕ್ಕೆಜೋಳ", sorghum: "ಜೋಳ", pearl_millet: "ಸಜ್ಜೆ",
        finger_millet: "ರಾಗಿ", chickpea: "ಕಡಲೆ", pigeonpea: "ತೊಗರಿ", groundnut: "ಕಡಲೆಕಾಯಿ",
        soybean: "ಸೋಯಾಬೀನ್", cotton: "ಹತ್ತಿ", sugarcane: "ಕಬ್ಬು", potato: "ಆಲೂಗಡ್ಡೆ",
        tomato: "ಟೊಮೇಟೊ", onion: "ಈರುಳ್ಳಿ", mustard: "ಸಾಸಿವೆ" },
  ta: { rice: "நெல்", wheat: "கோதுமை", maize: "மக்காச்சோளம்", sorghum: "சோளம்", pearl_millet: "கம்பு",
        finger_millet: "கேழ்வரகு", chickpea: "கொண்டைக்கடலை", pigeonpea: "துவரை", groundnut: "நிலக்கடலை",
        soybean: "சோயாபீன்", cotton: "பருத்தி", sugarcane: "கரும்பு", potato: "உருளைக்கிழங்கு",
        tomato: "தக்காளி", onion: "வெங்காயம்", mustard: "கடுகு" },
};

const LANG_STORAGE_KEY = "soil-analytics-lang";
let currentLang = "en";

function loadLanguage() {
  try {
    const saved = localStorage.getItem(LANG_STORAGE_KEY);
    if (saved && STRINGS[saved]) currentLang = saved;
  } catch {
    // Private browsing can throw on localStorage; English is a safe default.
  }
  document.documentElement.lang = currentLang;
  return currentLang;
}

function setLanguage(code) {
  if (!STRINGS[code]) return false;
  currentLang = code;
  document.documentElement.lang = code;
  try { localStorage.setItem(LANG_STORAGE_KEY, code); } catch { /* ignore */ }
  return true;
}

function getLanguage() {
  return currentLang;
}

/* Translate a key. Falls back to English, then to the key itself, so a missing
   string shows readable English rather than a blank or "adv.title". */
function t(key, lang) {
  const code = lang || currentLang;
  const table = STRINGS[code];
  if (table && table[key] !== undefined) return table[key];
  const en = STRINGS.en[key];
  return en !== undefined ? en : key;
}

/* Translate a crop key coming from the backend. The English name is supplied by
   the caller, because the backend already sends a display name. */
function tCrop(key, englishName) {
  const table = CROP_NAMES[currentLang];
  if (table && table[key]) return table[key];
  return englishName || key;
}

/* How many English keys this language has not translated. Shown on the language
   screen so the gap is a number on the page, not a claim in a README. */
function untranslatedCount(code) {
  const table = STRINGS[code] || {};
  return Object.keys(STRINGS.en).filter((k) => table[k] === undefined).length;
}

/* BCP-47 tags for speech synthesis and the lang attribute. */
const SPEECH_LOCALE = { en: "en-IN", hi: "hi-IN", kn: "kn-IN", ta: "ta-IN" };

loadLanguage();
