"""Language choice for the main screen text. Typed text, research data and university pages stay in English."""
import streamlit as st

LANGS = {"English": "en", "हिन्दी (Hindi)": "hi", "中文 (Chinese, Simplified)": "zh", "Español (Spanish)": "es",
         "Français (French)": "fr"}

# English text -> {language code: translation}
T = {
    "Language": {"hi": "भाषा", "zh": "语言", "es": "Idioma", "fr": "Langue"},
    "I am looking for": {"hi": "मैं क्या खोज रहा हूँ", "zh": "我想查找", "es": "Estoy buscando", "fr": "Je recherche"},
    "PhD": {"hi": "पीएचडी", "zh": "博士", "es": "Doctorado", "fr": "Doctorat"},
    "Internship": {"hi": "इंटर्नशिप", "zh": "实习", "es": "Prácticas", "fr": "Stage"},
    "Universities": {"hi": "विश्वविद्यालय", "zh": "大学", "es": "Universidades", "fr": "Universités"},
    "When do you want to start?": {"hi": "आप कब शुरू करना चाहते हैं?", "zh": "你想什么时候开始？",
                                   "es": "¿Cuándo quieres empezar?", "fr": "Quand voulez-vous commencer ?"},
    "Course level": {"hi": "कोर्स का स्तर", "zh": "课程层次", "es": "Nivel del curso", "fr": "Niveau du cursus"},
    "PhD (doctorate)": {"hi": "पीएचडी (डॉक्टरेट)", "zh": "博士", "es": "Doctorado", "fr": "Doctorat"},
    "Master's": {"hi": "मास्टर्स", "zh": "硕士", "es": "Máster", "fr": "Master"},
    "Bachelor's": {"hi": "बैचलर्स", "zh": "本科", "es": "Grado", "fr": "Licence"},
    "Diploma or certificate": {"hi": "डिप्लोमा या सर्टिफिकेट", "zh": "文凭或证书", "es": "Diploma o certificado",
                               "fr": "Diplôme ou certificat"},
    "Field": {"hi": "क्षेत्र", "zh": "领域", "es": "Campo", "fr": "Domaine"},
    "All fields": {"hi": "सभी क्षेत्र", "zh": "所有领域", "es": "Todos los campos", "fr": "Tous les domaines"},
    "Subfields (optional)": {"hi": "उप-क्षेत्र (वैकल्पिक)", "zh": "子领域（可选）", "es": "Subcampos (opcional)",
                             "fr": "Sous-domaines (facultatif)"},
    "Topic or keywords (optional)": {"hi": "विषय या कीवर्ड (वैकल्पिक)", "zh": "主题或关键词（可选）",
                                     "es": "Tema o palabras clave (opcional)", "fr": "Sujet ou mots-clés (facultatif)"},
    "Describe your research area (required, any length)": {
        "hi": "अपना शोध क्षेत्र बताइए (ज़रूरी, कितना भी लंबा)", "zh": "描述你的研究方向（必填，长度不限）",
        "es": "Describe tu área de investigación (obligatorio, cualquier longitud)",
        "fr": "Décrivez votre domaine de recherche (obligatoire, de n'importe quelle longueur)"},
    "Your past work: papers or projects (optional, but it improves the match)": {
        "hi": "आपका पिछला काम: पेपर या प्रोजेक्ट (वैकल्पिक, पर मैच बेहतर होता है)",
        "zh": "你以往的工作：论文或项目（可选，但会提高匹配度）",
        "es": "Tu trabajo previo: artículos o proyectos (opcional, mejora la coincidencia)",
        "fr": "Vos travaux passés : articles ou projets (facultatif, améliore la correspondance)"},
    "Your highest qualification (finished or in progress, optional)": {
        "hi": "आपकी सबसे ऊँची योग्यता (पूरी या चल रही, वैकल्पिक)", "zh": "你的最高学历（已完成或在读，可选）",
        "es": "Tu titulación más alta (terminada o en curso, opcional)",
        "fr": "Votre diplôme le plus élevé (obtenu ou en cours, facultatif)"},
    "Not selected": {"hi": "चुना नहीं गया", "zh": "未选择", "es": "Sin seleccionar", "fr": "Non renseigné"},
    "Other": {"hi": "अन्य", "zh": "其他", "es": "Otro", "fr": "Autre"},
    "Country": {"hi": "देश", "zh": "国家", "es": "País", "fr": "Pays"},
    "State / region": {"hi": "राज्य / क्षेत्र", "zh": "州 / 地区", "es": "Estado / región", "fr": "État / région"},
    "City": {"hi": "शहर", "zh": "城市", "es": "Ciudad", "fr": "Ville"},
    "Advanced options": {"hi": "उन्नत विकल्प", "zh": "高级选项", "es": "Opciones avanzadas", "fr": "Options avancées"},
    "Find professors": {"hi": "प्रोफेसर खोजें", "zh": "查找教授", "es": "Buscar profesores", "fr": "Trouver des professeurs"},
    "Find labs and professors": {"hi": "लैब और प्रोफेसर खोजें", "zh": "查找实验室和教授", "es": "Buscar laboratorios y profesores",
                                 "fr": "Trouver des laboratoires et des professeurs"},
    "Find universities": {"hi": "विश्वविद्यालय खोजें", "zh": "查找大学", "es": "Buscar universidades",
                          "fr": "Trouver des universités"},
    "↺ Reset": {"hi": "↺ रीसेट", "zh": "↺ 重置", "es": "↺ Reiniciar", "fr": "↺ Réinitialiser"},
    "Find your PhD professors": {"hi": "अपने पीएचडी प्रोफेसर खोजें", "zh": "查找你的博士导师",
                                 "es": "Encuentra a tus profesores de doctorado", "fr": "Trouvez vos professeurs de doctorat"},
    "Describe your research area and we do the rest.": {
        "hi": "अपना शोध क्षेत्र बताइए, बाकी हम करेंगे।", "zh": "描述你的研究方向，其余交给我们。",
        "es": "Describe tu área de investigación y nosotros hacemos el resto.",
        "fr": "Décrivez votre domaine de recherche, nous nous occupons du reste."},
    "Find your internship lab": {"hi": "अपनी इंटर्नशिप लैब खोजें", "zh": "查找你的实习实验室",
                                 "es": "Encuentra tu laboratorio de prácticas", "fr": "Trouvez votre laboratoire de stage"},
    "Describe what you can work on and we find the labs.": {
        "hi": "बताइए आप किस पर काम कर सकते हैं, हम लैब ढूँढेंगे।", "zh": "描述你能做的工作，我们为你找实验室。",
        "es": "Describe en qué puedes trabajar y buscamos los laboratorios.",
        "fr": "Décrivez ce sur quoi vous pouvez travailler et nous trouvons les laboratoires."},
    "Pick your field, place and start term. No description needed.": {
        "hi": "क्षेत्र, जगह और शुरू होने का समय चुनिए। विवरण की ज़रूरत नहीं।",
        "zh": "选择领域、地点和入学学期即可，无需描述。",
        "es": "Elige tu campo, lugar y fecha de inicio. No hace falta descripción.",
        "fr": "Choisissez votre domaine, le lieu et la date de début. Aucune description nécessaire."},
    "Your matches": {"hi": "आपके मैच", "zh": "你的匹配结果", "es": "Tus coincidencias", "fr": "Vos résultats"},
    "← New search": {"hi": "← नई खोज", "zh": "← 新搜索", "es": "← Nueva búsqueda", "fr": "← Nouvelle recherche"},
    "✏️ Edit search": {"hi": "✏️ खोज बदलें", "zh": "✏️ 修改搜索", "es": "✏️ Editar búsqueda", "fr": "✏️ Modifier la recherche"},
    "🔄 Refresh live data": {"hi": "🔄 ताज़ा डेटा", "zh": "🔄 刷新实时数据", "es": "🔄 Actualizar datos",
                             "fr": "🔄 Actualiser les données"},
    "Start term": {"hi": "शुरू होने का समय", "zh": "入学学期", "es": "Inicio", "fr": "Début"},
    "Your qualification": {"hi": "आपकी योग्यता", "zh": "你的学历", "es": "Tu titulación", "fr": "Votre diplôme"},
    "Edit without starting over": {"hi": "दोबारा शुरू किए बिना बदलें", "zh": "无需重新开始即可修改",
                                   "es": "Editar sin empezar de nuevo", "fr": "Modifier sans tout recommencer"},
    "Universities found": {"hi": "मिले विश्वविद्यालय", "zh": "找到的大学", "es": "Universidades encontradas",
                           "fr": "Universités trouvées"},
    "Research ranking": {"hi": "शोध रैंकिंग", "zh": "科研排名", "es": "Ranking de investigación", "fr": "Classement de recherche"},
    "Compare table": {"hi": "तुलना तालिका", "zh": "对比表", "es": "Tabla comparativa", "fr": "Tableau comparatif"},
    "About": {"hi": "जानकारी", "zh": "说明", "es": "Acerca de", "fr": "À propos"},
    "Only with my start term": {"hi": "सिर्फ़ मेरे शुरू होने के समय वाले", "zh": "仅显示有我入学学期的",
                                "es": "Solo con mi fecha de inicio", "fr": "Seulement avec ma date de début"},
    "Download as CSV": {"hi": "CSV डाउनलोड करें", "zh": "下载 CSV", "es": "Descargar CSV", "fr": "Télécharger en CSV"},
    "Typed text stays in English. Research data and university pages are in English.": {
        "hi": "लिखा हुआ टेक्स्ट अंग्रेज़ी में ही रहता है। शोध डेटा और विश्वविद्यालय के पेज अंग्रेज़ी में हैं।",
        "zh": "输入的文字仍使用英文。研究数据和大学页面为英文。",
        "es": "El texto que escribes sigue en inglés. Los datos de investigación y las páginas de las universidades están en inglés.",
        "fr": "Le texte saisi reste en anglais. Les données de recherche et les pages des universités sont en anglais."},
}


def code():
    return LANGS.get(st.session_state.get("lang_name", "English"), "en")


def t(text):
    """Translate one UI string. Anything without a translation stays English."""
    c = code()
    if c == "en":
        return text
    return T.get(text, {}).get(c, text)


def picker(container=None):
    """Small language box. Choice is kept for the whole visit."""
    box = container or st
    box.selectbox("🌐 Language", list(LANGS), key="lang_name", label_visibility="collapsed",
                  help="Changes the main screen text. " + T_NOTE)
    if code() != "en":
        box.caption(t("Typed text stays in English. Research data and university pages are in English."))


T_NOTE = "Typed text, research data and university pages stay in English."
