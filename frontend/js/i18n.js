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
    "help.open": "What does this mean?",
    "act.close": "Close",
    "help.nitrogen": "Drives leaf and stem growth. Reported in kg per hectare. Below about 280 is low, above 560 is high. It leaches away with rain, so it is the nutrient that most often needs topping up.",
    "help.phosphorus": "Builds roots, flowers and grain. Below about 10 kg/ha is low, above 25 is high. It moves very little in soil, so it is placed near the root rather than spread on top.",
    "help.potassium": "Helps the plant manage water and resist disease. Below about 110 kg/ha is low, above 280 is high.",
    "help.ph": "How acidic or alkaline the soil is. Around 6.5 to 7.0 suits most crops. Below 5.5 locks up phosphorus and needs lime; above 8.5 locks up iron and zinc and needs gypsum.",
    "help.organic_matter": "Decayed plant and animal material. It holds water and nutrients and feeds soil life. Below 1% the soil holds very little of either. Raised slowly with manure, compost and returned crop residue.",
    "help.moisture": "Water held in the soil as a percentage. Around 25% suits most crops. Below 12% is dry.",
    "help.soil_health_score": "A single 0-100 summary of the six measured values against published bands. It is arithmetic over your own readings, not a trained model, and it is a starting point for conversation rather than a grade.",
    "help.deficiency_model": "A gradient-boosted classifier predicting which nutrient is most limiting. It is trained on synthetic samples generated from published soil-test bands, not on field trial results, so it carries trained_on_real_data: false on every response.",
    "help.soil_type_cnn": "An EfficientNet-B0 network that classifies the soil TYPE from a photograph. It never estimates nutrient values. Trained on 1,189 public research photographs: 86.11% accurate overall, but only F1 0.42 on alluvial soil, which had 36 training images.",
    "help.grad_cam": "A heatmap showing which parts of the photograph most influenced the soil-type prediction. Useful for spotting when the model is reading the background or a shadow rather than the soil.",
    "help.fusion": "Combines the photograph's soil-type prediction with the soil test prediction, weighted by how confident each one is. When the image model is unavailable or unsure, it says so and uses the test values alone.",
    "help.p_value": "How likely this trend could be a coincidence. Below 0.05 the app reports a trend; above it, the readings vary too much around the line to tell the slope apart from no change at all.",
    "help.r_squared": "How closely the readings sit on the fitted line, from 0 to 1. A high value means the line describes the readings well. It does not mean the trend will continue.",
    "help.confidence_interval": "The range of rates consistent with your readings. A wide range means few readings or scattered ones. Judge the trend by the whole range, not the single number.",
    "help.projection": "When this measure reaches a level that becomes a practical problem, at the fitted rate. It assumes management continues unchanged, so it is a reason to change it rather than a forecast of what must happen.",
    "help.rules_badge": "This result comes from published threshold values and arithmetic, not from a trained model. It is reproducible and can be checked by hand.",
    "help.synthetic_badge": "This model was trained on generated samples rather than real field data, so its accuracy figure describes the generated data and not your field.",
    "help.suitability": "A 0-100 score ranking crops against this soil, weighting pH, each nutrient, organic matter and water need. It reflects soil fit only, not market price, local practice or your own experience.",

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
    "help.open": "इसका क्या अर्थ है?",
    "act.close": "बंद करें",
    "help.nitrogen": "पत्तियों और तनों की वृद्धि के लिए। किलोग्राम प्रति हेक्टेयर में। लगभग 280 से कम कम है, 560 से अधिक अधिक है। वर्षा के साथ बह जाता है, इसलिए इसे सबसे अधिक बार भरना पड़ता है।",
    "help.phosphorus": "जड़, फूल और दाने बनाता है। लगभग 10 kg/ha से कम कम है, 25 से अधिक अधिक है। मिट्टी में बहुत कम चलता है, इसलिए इसे जड़ के पास डाला जाता है।",
    "help.potassium": "पौधे को पानी संभालने और रोग सहने में मदद करता है। लगभग 110 kg/ha से कम कम, 280 से अधिक अधिक।",
    "help.ph": "मिट्टी कितनी अम्लीय या क्षारीय है। अधिकांश फसलों के लिए 6.5 से 7.0 ठीक है। 5.5 से कम पर फ़ॉस्फ़ोरस बंध जाता है और चूना चाहिए; 8.5 से अधिक पर लोहा और जस्ता बंध जाते हैं और जिप्सम चाहिए।",
    "help.organic_matter": "सड़ा हुआ पौध और पशु पदार्थ। यह पानी और पोषक तत्व रोकता है और मिट्टी के जीवों को भोजन देता है। 1% से कम पर मिट्टी बहुत कम रोक पाती है। गोबर, कम्पोस्ट और फसल अवशेष से धीरे-धीरे बढ़ता है।",
    "help.moisture": "मिट्टी में रुका पानी, प्रतिशत में। अधिकांश फसलों के लिए लगभग 25% ठीक है। 12% से कम सूखा है।",
    "help.soil_health_score": "छह मापों का 0-100 का एक सारांश, प्रकाशित सीमाओं के विरुद्ध। यह आपके अपने पाठों पर गणित है, प्रशिक्षित मॉडल नहीं।",
    "help.deficiency_model": "कौन सा पोषक तत्व सबसे अधिक सीमित है, यह बताने वाला मॉडल। यह प्रकाशित सीमाओं से बनाए गए कृत्रिम नमूनों पर प्रशिक्षित है, खेत के परिणामों पर नहीं।",
    "help.soil_type_cnn": "फ़ोटो से मिट्टी का प्रकार पहचानने वाला नेटवर्क। यह कभी पोषक मान नहीं निकालता। 1,189 सार्वजनिक शोध तस्वीरों पर प्रशिक्षित: कुल 86.11% सही, पर जलोढ़ मिट्टी पर केवल F1 0.42।",
    "help.grad_cam": "तस्वीर के किन हिस्सों ने भविष्यवाणी को सबसे अधिक प्रभावित किया, यह दिखाने वाला नक़्शा। यह पकड़ने में मदद करता है कि मॉडल मिट्टी देख रहा है या पृष्ठभूमि।",
    "help.fusion": "तस्वीर की भविष्यवाणी और मिट्टी जाँच की भविष्यवाणी को उनके भरोसे के अनुसार मिलाता है। जब छवि मॉडल उपलब्ध या निश्चित नहीं होता, वह यह कहकर केवल जाँच मानों का उपयोग करता है।",
    "help.p_value": "यह प्रवृत्ति संयोग होने की कितनी संभावना है। 0.05 से कम पर ऐप प्रवृत्ति बताता है; उससे अधिक पर पाठ रेखा के आसपास इतने बिखरे हैं कि अंतर नहीं बताया जा सकता।",
    "help.r_squared": "पाठ फ़िट रेखा पर कितने पास बैठते हैं, 0 से 1 तक। अधिक मान का अर्थ है रेखा पाठों का अच्छा वर्णन करती है। इसका अर्थ यह नहीं कि प्रवृत्ति चलती रहेगी।",
    "help.confidence_interval": "आपके पाठों के अनुरूप दरों की सीमा। चौड़ी सीमा का अर्थ है कम या बिखरे पाठ। पूरी सीमा से निर्णय लें, एक संख्या से नहीं।",
    "help.projection": "वर्तमान दर पर यह माप कब समस्या बनने वाले स्तर तक पहुँचेगा। यह मानता है कि प्रबंधन वैसा ही रहेगा, इसलिए यह बदलने का कारण है, होनी का पूर्वानुमान नहीं।",
    "help.rules_badge": "यह परिणाम प्रकाशित सीमा मानों और गणित से आता है, प्रशिक्षित मॉडल से नहीं। इसे हाथ से जाँचा जा सकता है।",
    "help.synthetic_badge": "यह मॉडल वास्तविक खेत डेटा के बजाय बनाए गए नमूनों पर प्रशिक्षित है, इसलिए इसका सटीकता अंक आपके खेत का वर्णन नहीं करता।",
    "help.suitability": "इस मिट्टी के विरुद्ध फसलों का 0-100 अंक, जिसमें pH, पोषक तत्व, कार्बनिक पदार्थ और पानी की आवश्यकता शामिल है। यह केवल मिट्टी के मेल को दर्शाता है, बाज़ार भाव या स्थानीय प्रथा को नहीं।",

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
    "help.open": "ಇದರ ಅರ್ಥವೇನು?",
    "act.close": "ಮುಚ್ಚಿ",
    "help.nitrogen": "ಎಲೆ ಮತ್ತು ಕಾಂಡದ ಬೆಳವಣಿಗೆಗೆ. ಹೆಕ್ಟೇರಿಗೆ ಕಿಲೋಗ್ರಾಂನಲ್ಲಿ. ಸುಮಾರು 280ಕ್ಕಿಂತ ಕಡಿಮೆ ಕಡಿಮೆ, 560ಕ್ಕಿಂತ ಹೆಚ್ಚು ಹೆಚ್ಚು. ಮಳೆಯೊಂದಿಗೆ ಕೊಚ್ಚಿಹೋಗುತ್ತದೆ.",
    "help.phosphorus": "ಬೇರು, ಹೂವು ಮತ್ತು ಕಾಳು ಕಟ್ಟುತ್ತದೆ. ಸುಮಾರು 10 kg/ha ಕ್ಕಿಂತ ಕಡಿಮೆ ಕಡಿಮೆ, 25ಕ್ಕಿಂತ ಹೆಚ್ಚು ಹೆಚ್ಚು. ಮಣ್ಣಿನಲ್ಲಿ ಬಹಳ ಕಡಿಮೆ ಚಲಿಸುತ್ತದೆ.",
    "help.potassium": "ಸಸ್ಯಕ್ಕೆ ನೀರು ನಿಭಾಯಿಸಲು ಮತ್ತು ರೋಗ ತಡೆಯಲು ಸಹಾಯ ಮಾಡುತ್ತದೆ. ಸುಮಾರು 110 kg/ha ಕ್ಕಿಂತ ಕಡಿಮೆ ಕಡಿಮೆ, 280ಕ್ಕಿಂತ ಹೆಚ್ಚು ಹೆಚ್ಚು.",
    "help.ph": "ಮಣ್ಣು ಎಷ್ಟು ಆಮ್ಲೀಯ ಅಥವಾ ಕ್ಷಾರೀಯ. ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ 6.5 ರಿಂದ 7.0 ಸೂಕ್ತ. 5.5ಕ್ಕಿಂತ ಕಡಿಮೆ ಇದ್ದರೆ ಸುಣ್ಣ ಬೇಕು; 8.5ಕ್ಕಿಂತ ಹೆಚ್ಚು ಇದ್ದರೆ ಜಿಪ್ಸಂ ಬೇಕು.",
    "help.organic_matter": "ಕೊಳೆತ ಸಸ್ಯ ಮತ್ತು ಪ್ರಾಣಿ ಪದಾರ್ಥ. ಇದು ನೀರು ಮತ್ತು ಪೋಷಕಾಂಶಗಳನ್ನು ಹಿಡಿದಿಡುತ್ತದೆ. 1%ಕ್ಕಿಂತ ಕಡಿಮೆ ಇದ್ದರೆ ಮಣ್ಣು ಬಹಳ ಕಡಿಮೆ ಹಿಡಿಯುತ್ತದೆ. ಗೊಬ್ಬರ ಮತ್ತು ಬೆಳೆ ಉಳಿಕೆಯಿಂದ ನಿಧಾನವಾಗಿ ಹೆಚ್ಚುತ್ತದೆ.",
    "help.moisture": "ಮಣ್ಣಿನಲ್ಲಿ ಉಳಿದ ನೀರು, ಶೇಕಡಾವಾರು. ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ ಸುಮಾರು 25% ಸೂಕ್ತ. 12%ಕ್ಕಿಂತ ಕಡಿಮೆ ಒಣಗಿದೆ.",
    "help.soil_health_score": "ಆರು ಅಳತೆಗಳ 0-100 ಸಾರಾಂಶ, ಪ್ರಕಟಿತ ಮಿತಿಗಳ ವಿರುದ್ಧ. ಇದು ನಿಮ್ಮ ಸ್ವಂತ ಓದುವಿಕೆಗಳ ಮೇಲಿನ ಗಣಿತ, ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯಲ್ಲ.",
    "help.deficiency_model": "ಯಾವ ಪೋಷಕಾಂಶ ಹೆಚ್ಚು ಸೀಮಿತಗೊಳಿಸುತ್ತಿದೆ ಎಂದು ಊಹಿಸುವ ಮಾದರಿ. ಇದು ಪ್ರಕಟಿತ ಮಿತಿಗಳಿಂದ ರಚಿಸಿದ ಕೃತಕ ಮಾದರಿಗಳ ಮೇಲೆ ತರಬೇತಿ ಪಡೆದಿದೆ, ಕ್ಷೇತ್ರ ಫಲಿತಾಂಶಗಳ ಮೇಲೆ ಅಲ್ಲ.",
    "help.soil_type_cnn": "ಫೋಟೋದಿಂದ ಮಣ್ಣಿನ ಪ್ರಕಾರವನ್ನು ಗುರುತಿಸುವ ಜಾಲ. ಇದು ಎಂದಿಗೂ ಪೋಷಕಾಂಶ ಮೌಲ್ಯಗಳನ್ನು ಅಂದಾಜಿಸುವುದಿಲ್ಲ. 1,189 ಸಾರ್ವಜನಿಕ ಸಂಶೋಧನಾ ಚಿತ್ರಗಳ ಮೇಲೆ ತರಬೇತಿ: ಒಟ್ಟು 86.11% ಸರಿ, ಆದರೆ ಮೆಕ್ಕಲು ಮಣ್ಣಿನಲ್ಲಿ ಕೇವಲ F1 0.42.",
    "help.grad_cam": "ಫೋಟೋದ ಯಾವ ಭಾಗಗಳು ಊಹೆಯನ್ನು ಹೆಚ್ಚು ಪ್ರಭಾವಿಸಿದವು ಎಂದು ತೋರಿಸುವ ನಕ್ಷೆ. ಮಾದರಿ ಮಣ್ಣನ್ನು ನೋಡುತ್ತಿದೆಯೇ ಅಥವಾ ಹಿನ್ನೆಲೆಯನ್ನೇ ಎಂದು ತಿಳಿಯಲು ಸಹಾಯಕ.",
    "help.fusion": "ಫೋಟೋದ ಊಹೆ ಮತ್ತು ಮಣ್ಣು ಪರೀಕ್ಷೆಯ ಊಹೆಯನ್ನು ಅವುಗಳ ವಿಶ್ವಾಸದ ಪ್ರಕಾರ ಸೇರಿಸುತ್ತದೆ. ಚಿತ್ರ ಮಾದರಿ ಲಭ್ಯವಿಲ್ಲದಿದ್ದರೆ, ಅದನ್ನು ಹೇಳಿ ಪರೀಕ್ಷಾ ಮೌಲ್ಯಗಳನ್ನು ಮಾತ್ರ ಬಳಸುತ್ತದೆ.",
    "help.p_value": "ಈ ಪ್ರವೃತ್ತಿ ಕಾಕತಾಳೀಯವಾಗಿರುವ ಸಾಧ್ಯತೆ ಎಷ್ಟು. 0.05ಕ್ಕಿಂತ ಕಡಿಮೆ ಇದ್ದರೆ ಆ್ಯಪ್ ಪ್ರವೃತ್ತಿ ತೋರಿಸುತ್ತದೆ; ಹೆಚ್ಚಿದ್ದರೆ ಓದುವಿಕೆಗಳು ತುಂಬಾ ಚದುರಿವೆ.",
    "help.r_squared": "ಓದುವಿಕೆಗಳು ಫಿಟ್ ರೇಖೆಗೆ ಎಷ್ಟು ಹತ್ತಿರ, 0 ರಿಂದ 1. ಹೆಚ್ಚಿನ ಮೌಲ್ಯ ಎಂದರೆ ರೇಖೆ ಓದುವಿಕೆಗಳನ್ನು ಚೆನ್ನಾಗಿ ವಿವರಿಸುತ್ತದೆ. ಪ್ರವೃತ್ತಿ ಮುಂದುವರಿಯುತ್ತದೆ ಎಂದಲ್ಲ.",
    "help.confidence_interval": "ನಿಮ್ಮ ಓದುವಿಕೆಗಳಿಗೆ ಹೊಂದುವ ದರಗಳ ವ್ಯಾಪ್ತಿ. ಅಗಲವಾದ ವ್ಯಾಪ್ತಿ ಎಂದರೆ ಕಡಿಮೆ ಅಥವಾ ಚದುರಿದ ಓದುವಿಕೆಗಳು. ಇಡೀ ವ್ಯಾಪ್ತಿಯಿಂದ ನಿರ್ಧರಿಸಿ.",
    "help.projection": "ಪ್ರಸ್ತುತ ದರದಲ್ಲಿ ಈ ಅಳತೆ ಯಾವಾಗ ಸಮಸ್ಯೆಯಾಗುವ ಮಟ್ಟ ತಲುಪುತ್ತದೆ. ನಿರ್ವಹಣೆ ಹಾಗೇ ಮುಂದುವರಿಯುತ್ತದೆ ಎಂದು ಭಾವಿಸುತ್ತದೆ, ಆದ್ದರಿಂದ ಇದು ಬದಲಾಯಿಸಲು ಕಾರಣ.",
    "help.rules_badge": "ಈ ಫಲಿತಾಂಶ ಪ್ರಕಟಿತ ಮಿತಿ ಮೌಲ್ಯಗಳು ಮತ್ತು ಗಣಿತದಿಂದ ಬರುತ್ತದೆ, ತರಬೇತಿ ಪಡೆದ ಮಾದರಿಯಿಂದ ಅಲ್ಲ. ಕೈಯಿಂದ ಪರಿಶೀಲಿಸಬಹುದು.",
    "help.synthetic_badge": "ಈ ಮಾದರಿ ನಿಜವಾದ ಕ್ಷೇತ್ರ ದತ್ತಾಂಶದ ಬದಲು ರಚಿಸಿದ ಮಾದರಿಗಳ ಮೇಲೆ ತರಬೇತಿ ಪಡೆದಿದೆ, ಆದ್ದರಿಂದ ಅದರ ನಿಖರತೆ ನಿಮ್ಮ ಹೊಲವನ್ನು ವಿವರಿಸುವುದಿಲ್ಲ.",
    "help.suitability": "ಈ ಮಣ್ಣಿಗೆ ಬೆಳೆಗಳ 0-100 ಅಂಕ, pH, ಪೋಷಕಾಂಶಗಳು, ಸಾವಯವ ಪದಾರ್ಥ ಮತ್ತು ನೀರಿನ ಅಗತ್ಯವನ್ನು ತೂಗಿ. ಇದು ಮಣ್ಣಿನ ಹೊಂದಾಣಿಕೆಯನ್ನು ಮಾತ್ರ ತೋರಿಸುತ್ತದೆ, ಮಾರುಕಟ್ಟೆ ಬೆಲೆಯನ್ನಲ್ಲ.",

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
    "help.open": "இதன் பொருள் என்ன?",
    "act.close": "மூடு",
    "help.nitrogen": "இலை மற்றும் தண்டு வளர்ச்சிக்கு. ஹெக்டேருக்கு கிலோகிராமில். சுமார் 280க்கு குறைவானது குறைவு, 560க்கு மேல் அதிகம். மழையுடன் கரைந்து போகும்.",
    "help.phosphorus": "வேர், பூ மற்றும் தானியத்தை உருவாக்குகிறது. சுமார் 10 kg/ha க்கு குறைவானது குறைவு, 25க்கு மேல் அதிகம். மண்ணில் மிகக் குறைவாகவே நகரும்.",
    "help.potassium": "தாவரம் நீரை நிர்வகிக்கவும் நோயை எதிர்க்கவும் உதவுகிறது. சுமார் 110 kg/ha க்கு குறைவானது குறைவு, 280க்கு மேல் அதிகம்.",
    "help.ph": "மண் எவ்வளவு அமிலம் அல்லது காரம். பெரும்பாலான பயிர்களுக்கு 6.5 முதல் 7.0 பொருத்தம். 5.5க்கு கீழ் சுண்ணாம்பு தேவை; 8.5க்கு மேல் ஜிப்சம் தேவை.",
    "help.organic_matter": "மட்கிய தாவர மற்றும் விலங்குப் பொருள். இது நீரையும் ஊட்டச்சத்தையும் பிடித்து வைக்கிறது. 1%க்கு கீழ் மண் மிகக் குறைவாகவே பிடிக்கும். எரு, உரம் மற்றும் பயிர் எச்சத்தால் மெதுவாக உயரும்.",
    "help.moisture": "மண்ணில் உள்ள நீர், சதவீதத்தில். பெரும்பாலான பயிர்களுக்கு சுமார் 25% பொருத்தம். 12%க்கு கீழ் வறண்டது.",
    "help.soil_health_score": "ஆறு அளவீடுகளின் 0-100 சுருக்கம், வெளியிடப்பட்ட வரம்புகளுக்கு எதிராக. இது உங்கள் சொந்த அளவீடுகள் மீதான கணக்கு, பயிற்சி பெற்ற மாதிரி அல்ல.",
    "help.deficiency_model": "எந்த ஊட்டச்சத்து மிகவும் குறைவாக உள்ளது என்பதை கணிக்கும் மாதிரி. இது வெளியிடப்பட்ட வரம்புகளிலிருந்து உருவாக்கப்பட்ட செயற்கை மாதிரிகள் மீது பயிற்சி பெற்றது, வயல் முடிவுகள் மீது அல்ல.",
    "help.soil_type_cnn": "புகைப்படத்திலிருந்து மண் வகையை அடையாளம் காணும் வலையமைப்பு. இது ஒருபோதும் ஊட்டச்சத்து மதிப்புகளை மதிப்பிடாது. 1,189 பொது ஆராய்ச்சி படங்கள் மீது பயிற்சி: மொத்தம் 86.11% சரி, ஆனால் வண்டல் மண்ணில் F1 0.42 மட்டுமே.",
    "help.grad_cam": "புகைப்படத்தின் எந்தப் பகுதிகள் கணிப்பை அதிகம் பாதித்தன என்பதைக் காட்டும் வரைபடம். மாதிரி மண்ணைப் பார்க்கிறதா அல்லது பின்னணியையா என்று அறிய உதவும்.",
    "help.fusion": "புகைப்படக் கணிப்பையும் மண் பரிசோதனைக் கணிப்பையும் அவற்றின் நம்பிக்கையின்படி இணைக்கிறது. படமாதிரி கிடைக்கவில்லை என்றால், அதைச் சொல்லி பரிசோதனை மதிப்புகளை மட்டும் பயன்படுத்துகிறது.",
    "help.p_value": "இந்தப் போக்கு தற்செயலாக இருக்கும் வாய்ப்பு எவ்வளவு. 0.05க்கு கீழ் இருந்தால் செயலி போக்கைக் காட்டும்; அதற்கு மேல் அளவீடுகள் மிகவும் சிதறியுள்ளன.",
    "help.r_squared": "அளவீடுகள் பொருத்தப்பட்ட கோட்டுக்கு எவ்வளவு அருகில், 0 முதல் 1 வரை. அதிக மதிப்பு என்றால் கோடு அளவீடுகளை நன்கு விவரிக்கிறது. போக்கு தொடரும் என்று அர்த்தம் அல்ல.",
    "help.confidence_interval": "உங்கள் அளவீடுகளுக்கு பொருந்தும் விகிதங்களின் வரம்பு. அகலமான வரம்பு என்றால் குறைவான அல்லது சிதறிய அளவீடுகள். முழு வரம்பையும் கொண்டு தீர்மானியுங்கள்.",
    "help.projection": "தற்போதைய விகிதத்தில் இந்த அளவீடு எப்போது பிரச்சினையாகும் நிலையை அடையும். நிர்வாகம் அப்படியே தொடரும் என்று கருதுகிறது, எனவே இது மாற்றுவதற்கான காரணம்.",
    "help.rules_badge": "இந்த முடிவு வெளியிடப்பட்ட வரம்பு மதிப்புகள் மற்றும் கணக்கிலிருந்து வருகிறது, பயிற்சி பெற்ற மாதிரியிலிருந்து அல்ல. கையால் சரிபார்க்கலாம்.",
    "help.synthetic_badge": "இந்த மாதிரி உண்மையான வயல் தரவுக்கு பதிலாக உருவாக்கப்பட்ட மாதிரிகள் மீது பயிற்சி பெற்றது, எனவே அதன் துல்லியம் உங்கள் வயலை விவரிக்காது.",
    "help.suitability": "இந்த மண்ணுக்கு பயிர்களின் 0-100 மதிப்பெண், pH, ஊட்டச்சத்துகள், கரிமப் பொருள் மற்றும் நீர்த் தேவையை எடைபோட்டு. இது மண் பொருத்தத்தை மட்டுமே காட்டுகிறது, சந்தை விலையை அல்ல.",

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
