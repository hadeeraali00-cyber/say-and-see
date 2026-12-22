import io
import json
import zipfile

import streamlit as st
import streamlit.components.v1 as components

# sound: (words to listen to, words to read with sounds learned so far, sentence)
LESSONS = {
    "s": ("sun sock snake", "", ""),
    "a": ("apple ant add", "", ""),
    "t": ("top ten tent", "at sat", ""),
    "p": ("pig pen pot", "pat tap sap", "Pat sat."),
    "i": ("in ink insect", "it sit tip pit", "Pat it."),
    "n": ("net nose nut", "an in pan tin nip", "Nan sat in a pan."),
    "m": ("moon milk mat", "am man map mat", "I am Sam."),
    "d": ("dog duck door", "dad sad dip dim", "Dad and Sam sat."),
    "g": ("goat gum gate", "gap tag dig pig", "A pig did a dig."),
    "o": ("on off octopus", "on pot top mop dog", "The dog sat on a mat."),
}

st.title("🔤 Sounds")
letter = st.radio("Lesson", list(LESSONS), horizontal=True)
listen, read, sentence = LESSONS[letter]

PAGE = """
<style>
body{margin:0;font-family:Verdana,Arial,sans-serif;background:#eef6f3;color:#17323b;padding:16px;border-radius:12px}
h1{font-size:80px;margin:0}
p{font-size:18px}
button{font:inherit;font-size:28px;letter-spacing:.08em;margin:6px;padding:10px 16px;border-radius:10px;border:2px solid #2f6f68;background:#fff;color:inherit;cursor:pointer}

button{box-shadow:0 6px 0 #2f6f68,0 10px 14px #0003;transform:translateY(0);transition:transform .1s,box-shadow .1s}
button:active{transform:translateY(5px);box-shadow:0 1px 0 #2f6f68,0 2px 4px #0003}
@keyframes flip{from{transform:perspective(600px) rotateX(-90deg);opacity:0}to{transform:perspective(600px) rotateX(0);opacity:1}}
h1{display:inline-block;width:120px;line-height:120px;text-align:center;background:#ffe27a;border-radius:18px;color:#17323b;
text-shadow:2px 2px 0 #fff,5px 5px 0 #0002;box-shadow:0 10px 0 #c9a227,0 18px 22px #0003;animation:flip .7s backwards}
div button{animation:flip .5s backwards}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
<div id="page"></div>
<script>
const d = __DATA__, page = document.getElementById("page");
function add(tag, text) {
  const e = document.createElement(tag);
  e.textContent = text;
  page.append(e);
  return e;
}
function say(t) {
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(t);
  u.lang = "en-US"; u.rate = 0.7;
  speechSynthesis.speak(u);
}
function words(title, list) {
  if (!list) return;
  add("p", title);
  list.split(" ").forEach(w => add("button", w).onclick = () => say(w));
}
add("h1", d.letter);
add("p", "Grown-up: say the letter's sound, not its name. The child repeats it.");
words("Listen for the sound at the start.", d.listen);
if (d.read) {
  add("p", "Sound out each letter, blend them, then tap to check.");
  d.read.split(" ").forEach(w => add("button", [...w].join(" · ")).onclick = () => say(w));
}
if (d.sentence) {
  add("p", "Read the sentence, then tap to check.");
  add("button", d.sentence).onclick = () => say(d.sentence);
}
</script>
"""
data = {"letter": letter, "listen": listen, "read": read, "sentence": sentence}
components.html(PAGE.replace("__DATA__", json.dumps(data)), height=620, scrolling=True)

done = st.session_state.setdefault("done", set())
if st.button("I finished this lesson ⭐"):
    done.add(letter)
st.write("⭐" * len(done) or "No stars yet.")

st.subheader(f"Hear the sound “{letter}”")
sounds = st.session_state.setdefault("sounds", {})
if letter in sounds:
    st.audio(sounds[letter], format="audio/wav")
else:
    st.write("No sound recorded yet. A grown-up can add one below.")

with st.expander("Grown-ups: record your voice"):
    clip = st.audio_input("Say the sound, not the letter name", key=f"mic_{letter}")
    if clip and st.button("Use this recording"):
        sounds[letter] = clip.getvalue()
        st.rerun()

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for k, v in sounds.items():
            z.writestr(f"{k}.wav", v)
    st.download_button("Save all sounds to this device", buf.getvalue(), "sounds.zip")

    saved = st.file_uploader("Load saved sounds", type="zip")
    if saved and st.button("Load sounds"):
        with zipfile.ZipFile(saved) as z:
            for k in LESSONS:
                if f"{k}.wav" in z.namelist():
                    sounds[k] = z.read(f"{k}.wav")
        st.rerun()