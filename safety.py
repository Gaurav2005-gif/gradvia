"""Offensive-language filter. Blocks abusive text in many languages (also in Roman letters, e.g. Hindi typed in English).

Design:
- Latin-script words are matched as whole words, so innocent words that merely contain a bad string
  ("class", "assess", "Scunthorpe", "computation") are never blocked.
- Disguises are handled: f*ck, fvck, f u c k, fuuuck, f.u.c.k, leetspeak (sh1t), accents, spaced phrases.
- Non-Latin scripts (Devanagari, Cyrillic, Arabic, CJK, Tamil, ...) are matched as substrings.
- The list is deliberately conservative: mild words are not blocked.
To add words, put them in the lists below. Lowercase, no accents.
"""
import re
import unicodedata

# ----------------------------- Latin-script words (whole word match) -----------------------------
_RAW_WORDS = """
fuck fucks fucked fucker fuckers fucking fck fuk fuq fvck phuck motherfucker motherfuckers mofo
shit shits shitty shite bullshit bitch bitches bitchy bastard bastards asshole assholes arsehole
dickhead cunt cunts slut sluts whore whores twat twats wanker wankers prick pussy cocksucker jackass dumbass
retard retarded nigger niggers nigga niggas faggot faggots tranny chink spic kike
madarchod madarchodd maderchod madrchod madharchod madarchood bhenchod bhenchodd behenchod behnchod behenchodd
benchod bhnchod bhosdike bhosdika bhosdiwale bhosadike bhosadi bhosda bhosdi bhosdk bsdk bkl mkc
chutiya chutiye chutia chutiyapa chut chutad gandu gaandu gaand gandmara lund lauda lawda loda lode_ randi raand rand_
harami haramzada haramzade haramkhor kamina kamine kutta_ kuttiya bhadwa bhadwe bhadve bhadwi tatti jhaant jhant
chodu chod chodo chodna chodta chodu chudai chudai chudasi chudwa behen_ bahenchod bhen_ randwa
thevidiya thevdiya thevudiya punda pundai pundamavane ommala otha koothi soothu lanjakoduku lanjakodaka lanja dengu
dengey modda puku bokachoda khanki magir magi_ chudir chudbo zavadya zavla bhikarchot phuddi
puta puto putas putos mierda cabron cabrona pendejo pendeja joder gilipollas culero chingada chingar chingatumadre
verga pinche_ hijueputa
putain merde connard connasse salope encule enculee batard nique niquer
scheisse scheiss arschloch fotze hurensohn wichser schlampe ficken fick_
caralho porra_ foda_ viado buceta cuzao filhadaputa
cazzo stronzo stronza vaffanculo minchia puttana troia merda bastardo
blyat blyad blyat suka pizdec pizda huy khuy hui_ ebat eblan mudak gandon zalupa
sharmouta sharmota sharmuta kosomak kosommak
orospu amk siktir sikerim yarrak gotveren
kontol memek ngentot jancok bangsat anjing_
chikusho kisama sibal ssibal gaesaekki jiral byungshin
caonima shabi tamade wocao gundan
""".split()
_EXCLUDE = {"lund", "suka", "huy", "puku", "otha"}   # real names / ordinary words in other languages
LATIN_WORDS = {w for w in _RAW_WORDS if not w.endswith("_") and w not in _EXCLUDE}

# Phrases (spaces ignored, so "bhen chod" and "bhenchod" are the same)
LATIN_PHRASES = [
    "bhen chod", "behen chod", "behan chod", "madar chod", "maader chod", "maa ki", "teri maa", "teri ma ki", "teri behen",
    "bhen ke", "behen ke", "maa chod", "ma chod", "gaand maar", "gand mara", "lund le", "chut maar", "bhosdi ke",
    "tere baap", "fuck you", "fuck off", "fuck the", "son of a bitch", "piece of shit", "suck my", "go to hell",
    "filho da puta", "hijo de puta", "hijo de la chingada", "tu madre", "vete a la mierda", "va te faire", "fils de pute",
    "orospu cocugu", "ya kalb", "ibn sharmouta", "cao ni ma", "sha bi", "wo cao", "ni ma si le", "ta ma de",
    "mother fucker", "mother fuck",
]

# Strong stems: blocked even when glued inside a longer string of letters (spaces and symbols removed)
STRONG_STEMS = [
    "motherfuck", "madarchod", "maderchod", "behenchod", "bhenchod", "behnchod", "bhosdike", "bhosadike", "chutiya",
    "fuckyou", "fuckoff", "fuckthe", "asshole", "bitch", "bullshit", "hurensohn", "arschloch", "vaffanculo",
    "caonima", "putamadre", "hijueputa", "lanjakoduku", "thevidiya", "sharmouta", "gaandu", "bhosdi",
]

# ----------------------------- other scripts (substring match) -----------------------------
OTHER_SCRIPT = [
    # Devanagari (Hindi, Marathi, Nepali)
    "मादरचोद", "मादर चोद", "मादरचोद", "बहनचोद", "बहन चोद", "भेनचोद", "भेन चोद", "बेहनचोद", "भोसड़ी", "भोसडी", "भोसड़ीके",
    "चूतिया", "चुतिया", "चूतिये", "चुतिये", "गांडू", "गाँडू", "गांड", "गाँड", "लौड़ा", "लोड़ा", "लौडा", "लंड", "लण्ड",
    "रंडी", "रण्डी", "हरामी", "हरामज़ादा", "हरामजादा", "हरामखोर", "कमीना", "कुतिया", "भड़वा", "भड़वे", "झांट", "टट्टी",
    "तेरी माँ", "तेरी मां", "माँ की", "मां की", "चोदू", "चोदना", "चुदाई", "झवड्या", "भिकारचोट",
    # Bengali
    "মাগি", "খানকি", "চুদি", "চোদা", "বোকাচোদা", "মাদারচোদ",
    # Tamil / Telugu / Malayalam / Kannada
    "தேவடியா", "புண்டை", "ஓத்த", "கூதி", "சுன்னி", "లంజ", "దెంగు", "ముడ్డి", "పుకు", "പൂർ", "തേവിടിശ്ശി", "ಸೂಳೆ", "ಬೋಸಡಿ",
    # Gurmukhi (Punjabi)
    "ਚੋਦ", "ਭੈਣ ਚੋਦ", "ਫੁੱਦੀ",
    # Urdu / Arabic / Persian
    "مادرچود", "بہنچود", "حرامی", "چوتیا", "گانڈو", "لنڈ", "شرموطة", "شرموطه", "كس امك", "كسمك", "منيوك", "ابن الكلب",
    "ابن الشرموطة", "عرص", "کیر", "کونی", "جنده", "کسکش",
    # Cyrillic (Russian, Ukrainian, ...)
    "блять", "блядь", "бляд", "сука", "хуй", "хуя", "хуе", "пизда", "пизд", "пиздец", "ебать", "ебан", "ёбан", "мудак",
    "гандон", "залупа", "долбоеб", "долбоёб", "шлюха", "уебок",
    # Chinese
    "操你妈", "草泥马", "傻逼", "傻屄", "他妈的", "妈的", "我操", "我草", "王八蛋", "婊子", "狗屎", "滚蛋", "肏", "操你",
    # Japanese / Korean
    "ちくしょう", "チクショウ", "くたばれ", "死ね", "씨발", "시발", "개새끼", "병신", "좆", "지랄", "ㅅㅂ", "ㅂㅅ",
    # Thai / Greek / Hebrew
    "ไอ้สัส", "เหี้ย", "ควย", "หี", "γαμώτο", "μαλάκα", "πούτσα", "בן זונה", "כוס",
]

_LEET = str.maketrans({"@": "a", "4": "a", "3": "e", "1": "i", "!": "i", "|": "i", "0": "o", "$": "s", "5": "s",
                       "7": "t", "+": "t", "ß": "ss"})
_MASK = set("*#%&?_")


def _strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _variants(token):
    """Possible plain spellings of a token: leetspeak undone, masks filled in, repeated letters collapsed."""
    base = {token, token.translate(_LEET)}
    out = set()
    for b in base:
        if any(c in _MASK for c in b):
            # f*ck -> try each vowel (and nothing) in place of the first mask run
            filled = set()
            for v in ("u", "i", "e", "a", "o", ""):
                filled.add("".join(v if c in _MASK else c for c in b))
            out |= filled
        else:
            out.add(b)
    more = set()
    for o in out:
        more.add(o)
        more.add(re.sub(r"(.)\1{2,}", r"\1", o))     # fuuuck -> fuck
        more.add(re.sub(r"(.)\1{2,}", r"\1\1", o))   # shiiit -> shiit, cunnnt -> cunnt (keeps real doubles)
    return {re.sub(r"[^a-z]", "", m) for m in more if m}


def contains_offensive(text):
    """True if the text contains abusive language in any supported language."""
    if not text:
        return False
    low = text.lower()
    # 1) non-Latin scripts: substring match, also with spaces removed
    nospace = re.sub(r"\s+", "", low)
    for w in OTHER_SCRIPT:
        if w in low or w.replace(" ", "") in nospace:
            return True
    # 2) Latin script
    plain = _strip_accents(low)
    plain = plain.replace("ß", "ss")
    tokens = [t.strip(".,;:\"'()[]{}<>/\\-–—…") for t in re.split(r"\s+", plain)]
    tokens = [t for t in tokens if t]
    # whole words
    for t in tokens:
        for v in _variants(t):
            if v in LATIN_WORDS:
                return True
    # "f u c k", "f.u.c.k": runs of single characters joined
    run = []
    for t in tokens + [" "]:
        if len(t) == 1 and t != " ":
            run.append(t)
            continue
        if len(run) >= 3 and any(v in LATIN_WORDS for v in _variants("".join(run))):
            return True
        run = []
    # phrases and strong stems with every symbol and space removed
    words_only = " ".join(re.sub(r"[^a-z0-9]+", " ", plain.translate(_LEET)).split())
    squashed = words_only.replace(" ", "")
    for ph in LATIN_PHRASES:
        if f" {ph} " in f" {words_only} " or ph.replace(" ", "") in squashed and len(ph.replace(" ", "")) >= 8:
            return True
    for t in tokens:
        for v in _variants(t):
            if any(stem in v for stem in STRONG_STEMS):
                return True
    return False


def mask_offensive(text):
    """Replace every abusive word (or phrase) with stars. Returns (new_text, changed)."""
    if not text or not contains_offensive(text):
        return text, False
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    toks = [text[a:b] for a, b in spans]
    hide = [contains_offensive(t) for t in toks]
    for size in (2, 3):                                     # phrases such as "bhen chod"
        for i in range(len(toks) - size + 1):
            if any(hide[i:i + size]):
                continue
            if contains_offensive(" ".join(toks[i:i + size])):
                for j in range(i, i + size):
                    hide[j] = True
    i = 0
    while i < len(toks):                                    # "f u c k": runs of single letters
        j = i
        while j < len(toks) and len(re.sub(r"[\W_]", "", toks[j])) == 1:
            j += 1
        if j - i >= 3 and contains_offensive("".join(re.sub(r"[\W_]", "", x) for x in toks[i:j])):
            for k in range(i, j):
                hide[k] = True
        i = max(j, i + 1)
    for i in range(1, len(toks)):                           # "bhen chod": hide the first half too
        if hide[i] and not hide[i - 1] and re.sub(r"\W", "", toks[i - 1].lower()) in (
                "bhen", "behen", "behan", "madar", "maader", "maa", "ma", "bhenn"):
            hide[i - 1] = True
    out, last = [], 0
    for (a, b), t, h in zip(spans, toks, hide):
        out.append(text[last:a])
        out.append("*" * max(3, len(t)) if h else t)
        last = b
    out.append(text[last:])
    new = "".join(out)
    if contains_offensive(new):                             # something slipped through: hide everything
        new = re.sub(r"\S", "*", text)
    return new, True


# ----------------------------- live masking in the browser (while typing) -----------------------------
_LIVE_JS = r"""
<script>
(function () {
  var D = __DATA__;
  var LW = new Set(D.words), PH = D.phrases, SS = D.stems, OS = D.other;
  var LEET = {"@":"a","4":"a","3":"e","1":"i","!":"i","|":"i","0":"o","$":"s","5":"s","7":"t","+":"t"};
  var MASK = "*#%&?_";
  function norm(s){ return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/\u00df/g,"ss"); }
  function leet(s){ var o=""; for (var i=0;i<s.length;i++){ o += (LEET[s[i]] || s[i]); } return o; }
  function variants(t){
    var base = [t, leet(t)], out = [];
    base.forEach(function(b){
      var has = false; for (var i=0;i<b.length;i++){ if (MASK.indexOf(b[i]) >= 0) has = true; }
      if (has){ ["u","i","e","a","o",""].forEach(function(v){
        var x=""; for (var i=0;i<b.length;i++){ x += (MASK.indexOf(b[i])>=0 ? v : b[i]); } out.push(x); }); }
      else out.push(b);
    });
    var res = new Set();
    out.forEach(function(o){
      [o, o.replace(/(.)\1{2,}/g,"$1"), o.replace(/(.)\1{2,}/g,"$1$1")].forEach(function(m){
        var k = m.replace(/[^a-z]/g,""); if (k) res.add(k); });
    });
    return Array.from(res);
  }
  function trimTok(t){ return t.replace(/^[.,;:"'()\[\]{}<>\/\\\-\u2013\u2014\u2026]+|[.,;:"'()\[\]{}<>\/\\\-\u2013\u2014\u2026]+$/g,""); }
  function tokenBad(t){
    var v = variants(t);
    for (var i=0;i<v.length;i++){
      if (LW.has(v[i])) return true;
      for (var j=0;j<SS.length;j++){ if (v[i].indexOf(SS[j]) >= 0) return true; }
    }
    return false;
  }
  function otherBad(low){
    var ns = low.replace(/\s+/g,"");
    for (var i=0;i<OS.length;i++){ if (low.indexOf(OS[i])>=0 || ns.indexOf(OS[i].replace(/\s+/g,""))>=0) return true; }
    return false;
  }
  function phraseBad(toks){
    var words = toks.map(function(t){ return leet(t).replace(/[^a-z0-9]+/g," ").trim(); }).join(" ").replace(/\s+/g," ");
    var sq = words.replace(/ /g,"");
    for (var i=0;i<PH.length;i++){
      var p = PH[i];
      if ((" "+words+" ").indexOf(" "+p+" ") >= 0) return true;
      var ps = p.replace(/ /g,""); if (ps.length >= 8 && sq.indexOf(ps) >= 0) return true;
    }
    return false;
  }
  function bad(text){
    var low = text.toLowerCase();
    if (otherBad(low)) return true;
    var toks = norm(text).split(/\s+/).map(trimTok).filter(Boolean);
    for (var i=0;i<toks.length;i++){ if (tokenBad(toks[i])) return true; }
    if (phraseBad(toks)) return true;
    var run = [];
    for (var r=0;r<=toks.length;r++){
      var t1 = toks[r];
      if (t1 !== undefined && t1.length === 1){ run.push(t1); continue; }
      if (run.length >= 3 && tokenBad(run.join(""))) return true;
      run = [];
    }
    return false;
  }
  function mask(text){
    if (!bad(text)) return text;
    var spans = [], re = /\S+/g, m;
    while ((m = re.exec(text)) !== null) spans.push([m.index, m.index + m[0].length]);
    var toks = spans.map(function(s){ return text.slice(s[0], s[1]); });
    var hide = toks.map(function(t){ return bad(t); });
    [2,3].forEach(function(size){
      for (var i=0;i<=toks.length-size;i++){
        var any=false; for (var k=i;k<i+size;k++){ if (hide[k]) any=true; }
        if (any) continue;
        if (bad(toks.slice(i,i+size).join(" "))) for (var k2=i;k2<i+size;k2++) hide[k2]=true;
      }
    });
    var i2 = 0;
    while (i2 < toks.length){
      var j = i2;
      while (j < toks.length && toks[j].replace(/[\W_]/g,"").length === 1) j++;
      if (j - i2 >= 3){
        var joined = toks.slice(i2,j).map(function(x){ return x.replace(/[\W_]/g,""); }).join("");
        if (bad(joined)) for (var k3=i2;k3<j;k3++) hide[k3]=true;
      }
      i2 = Math.max(j, i2+1);
    }
    var firsts = ["bhen","behen","behan","madar","maader","maa","ma","bhenn"];
    for (var q=1;q<toks.length;q++){
      if (hide[q] && !hide[q-1] && firsts.indexOf(toks[q-1].toLowerCase().replace(/\W/g,"")) >= 0) hide[q-1]=true;
    }
    var out = "", last = 0;
    for (var n=0;n<toks.length;n++){
      out += text.slice(last, spans[n][0]);
      out += hide[n] ? new Array(Math.max(3, toks[n].length)+1).join("*") : toks[n];
      last = spans[n][1];
    }
    return out + text.slice(last);
  }
  window.__pmMaskText = mask;

  var doc;
  try { doc = window.parent.document; } catch (e) { return; }
  if (!doc || doc.__pmMaskOn) return;
  doc.__pmMaskOn = true;
  doc.addEventListener("input", function (ev) {
    var el = ev.target;
    if (!el || (el.tagName !== "TEXTAREA" && !(el.tagName === "INPUT" && el.type === "text"))) return;
    var old = el.value, nw = mask(old);
    if (nw === old) return;
    var pos = el.selectionStart;
    var proto = el.tagName === "TEXTAREA" ? window.parent.HTMLTextAreaElement.prototype : window.parent.HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, nw);
    var p = Math.min(nw.length, Math.max(0, pos + (nw.length - old.length)));
    try { el.setSelectionRange(p, p); } catch (e) {}
    el.dispatchEvent(new window.parent.Event("input", { bubbles: true }));
  }, true);

  // ---------- microphone buttons (speech to text) ----------
  var SR = window.parent.SpeechRecognition || window.parent.webkitSpeechRecognition;
  var st = doc.createElement("style");
  st.textContent = ".pm-mic{position:absolute;right:8px;top:33px;z-index:5;width:30px;height:30px;border:0;border-radius:8px;" +
    "background:transparent;cursor:pointer;font-size:18px;line-height:1;padding:0;opacity:.65;box-shadow:none}" +
    ".pm-mic:hover{opacity:1;background:rgba(109,74,255,.12)}.pm-mic.on{opacity:1;background:rgba(255,107,91,.25);animation:pmpulse 1s infinite}" +
    "@keyframes pmpulse{0%{box-shadow:0 0 0 0 rgba(255,107,91,.55)}100%{box-shadow:0 0 0 10px rgba(255,107,91,0)}}" +
    ".pm-mic-tip{position:absolute;right:44px;top:38px;font-size:12px;font-weight:700;color:#1F2340;background:#fff;" +
    "border:1px solid #1F2340;border-radius:8px;padding:2px 8px;z-index:5}";
  doc.head.appendChild(st);
  function setVal(field, value){
    var proto = field.tagName === "TEXTAREA" ? window.parent.HTMLTextAreaElement.prototype : window.parent.HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, "value").set.call(field, mask(value));
    field.dispatchEvent(new window.parent.Event("input", { bubbles: true }));
  }
  var MOBILE = /Android|iPhone|iPad|Mobile/i.test(window.navigator.userAgent || "");
  function place(b, field){ b.style.top = (field.offsetTop + 6) + "px"; }
  function attach(box){
    var field = box.querySelector("textarea, input[type=text]");
    if (!field) return;
    var have = box.querySelector(".pm-mic");
    if (have) { place(have, field); return; }
    var lab = (field.getAttribute("aria-label") || "").toLowerCase();
    if (lab.indexOf("email") >= 0 || lab.indexOf("password") >= 0) return;
    var b = doc.createElement("button");
    b.type = "button"; b.className = "pm-mic"; b.textContent = "\uD83C\uDF99\uFE0F";
    b.title = SR ? "Tap and speak. Tap again to stop." : "Voice typing needs Chrome or Edge";
    if (!SR) { b.style.opacity = ".4"; }
    box.style.position = "relative";
    field.style.paddingRight = "40px";
    box.appendChild(b);
    place(b, field);
    var rec = null, listening = false, tip = null, base = "", committed = "";
    function say(msg){
      if (!tip) { tip = doc.createElement("div"); tip.className = "pm-mic-tip"; box.appendChild(tip); }
      tip.textContent = msg; tip.style.top = (field.offsetTop + 10) + "px";
    }
    function stopUI(keepTip){
      listening = false; b.classList.remove("on"); b.textContent = "\uD83C\uDF99\uFE0F";
      if (tip && !keepTip) { tip.remove(); tip = null; }
    }
    function finish(){
      stopUI(false);
      try { field.focus(); field.blur(); } catch (x) {}   // lets Streamlit read the new text
    }
    function begin(){
      rec = new SR();
      rec.lang = D.lang || window.parent.navigator.language || "en-US";
      // phones: one phrase at a time, restarted automatically (continuous mode repeats words on Android)
      rec.continuous = !MOBILE; rec.interimResults = !MOBILE;
      rec.onresult = function(e){
        var fin = "", interim = "";
        for (var i = e.resultIndex; i < e.results.length; i++){
          var tr = e.results[i][0].transcript;
          if (e.results[i].isFinal) fin += tr + " "; else interim += tr;
        }
        if (MOBILE) {
          if (fin) committed = (committed + " " + fin).replace(/\s+/g, " ").trim();
          var shown = committed;
        } else {
          var all = "";
          for (var k = 0; k < e.results.length; k++) all += e.results[k][0].transcript + (e.results[k].isFinal ? " " : "");
          var shown = all.replace(/\s+/g, " ").trim();
        }
        var spoken = shown.replace(/\s+/g, " ").trim();
        setVal(field, base ? (base.replace(/\s+$/,"") + (spoken ? " " + spoken : "")) : spoken);
      };
      rec.onerror = function(e){
        var err = e && e.error;
        if (err === "no-speech" || err === "aborted") return;     // just restart or stop quietly
        if (err === "not-allowed" || err === "service-not-allowed") {
          listening = false; stopUI(true);
          say("Microphone is blocked. Tap the lock icon in the address bar, allow Microphone, then try again.");
        } else if (err === "network") {
          listening = false; stopUI(true);
          say("Voice typing needs an internet connection.");
        } else { listening = false; stopUI(true); say("Voice typing stopped (" + (err || "error") + ").") }
        setTimeout(function(){ if (tip && !listening) { tip.remove(); tip = null; } }, 6000);
      };
      rec.onend = function(){
        if (listening && MOBILE) { setTimeout(function(){ if (listening) { try { begin(); } catch (x) { finish(); } } }, 150); return; }
        if (listening) { finish(); return; }
        try { field.focus(); field.blur(); } catch (x) {}
      };
      rec.start();
    }
    b.addEventListener("click", function(ev){
      ev.preventDefault();
      if (!SR) { say("Voice typing needs Chrome or Edge. You can use the mic key on your keyboard instead."); setTimeout(function(){ if (tip) { tip.remove(); tip = null; } }, 5000); return; }
      if (listening) { listening = false; try { rec.stop(); } catch (x) {} finish(); return; }
      base = field.value; committed = "";
      try { begin(); } catch (x) { say("Could not start the microphone."); return; }
      listening = true; b.classList.add("on"); b.textContent = "\u23F9";
      say("Listening...");
    });
  }
  function scan(){
    doc.querySelectorAll('[data-testid="stTextArea"], [data-testid="stTextInput"]').forEach(attach);
  }
  scan();
  new window.parent.MutationObserver(scan).observe(doc.body, { childList: true, subtree: true });
})();
</script>
"""


def live_mask_script(lang=""):
    """JavaScript that hides abusive words the moment they are typed, and adds the microphone buttons.

    The code is placed in the page itself, not in the small helper frame, because Streamlit removes that
    frame on every page switch, and a removed frame stops the microphone buttons from appearing.
    """
    import json
    data = {"words": sorted(LATIN_WORDS), "phrases": LATIN_PHRASES, "stems": STRONG_STEMS, "other": OTHER_SCRIPT,
            "lang": lang}
    inner = _LIVE_JS.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    inner = inner.replace("<script>", "", 1).rsplit("</script>", 1)[0]
    inner = inner.replace("window.parent", "W")
    code = "(function(W){" + inner + "})(window);"
    lit = json.dumps(code).replace("</", "<\\/")
    return (
        "<script>(function(){var CODE=" + lit + ";"
        "try{var W=window.parent,d=W.document;if(d.getElementById('pm-live-js'))return;"
        "var s=d.createElement('script');s.id='pm-live-js';s.text=CODE;d.head.appendChild(s);}"
        "catch(e){try{(new Function('window',CODE))(window.parent);}catch(e2){}}"
        "})();</script>"
    )
