import json
import re

import pyphen
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Read With Me", page_icon="📖")
st.title("📖 Read With Me")

STORIES = {
    "Level 1: s a t p i n": "Pat sat. Nan sat in a pan. Pat it, Nan. Tap the tin.",
    "Level 2: add m d": "Sam sat. Dad sat. Dad and Sam sip. Sam did a dip.",
    "Level 3: add g o": "Tom and Sam sit on a mat. A dog sat on top. Tom pats the dog. Sam got a mop.",
    "My own story": "",
}
level = st.selectbox("Choose a story", list(STORIES))
text = st.text_area("Story (a grown-up can paste or change it)", STORIES[level], max_chars=3000)

splitter = pyphen.Pyphen(lang="en_US")
sentences = [[{"w": w, "parts": re.sub(r"[A-Za-z]+", lambda m: splitter.inserted(m[0], "·"), w)}
              for w in s.split()]
             for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
if not sentences:
    st.info("Add a story to start reading.")
    st.stop()

PAGE = """
<style>
body{margin:0;font-family:Verdana,Arial,sans-serif;background:#eef6f3;color:#17323b;padding:16px;border-radius:12px}
#line{font-size:32px;line-height:2;letter-spacing:.06em;word-spacing:.35em;min-height:200px}
button{font:inherit;cursor:pointer;border-radius:8px;border:2px solid #2f6f68;background:#fff;color:inherit}
#line button{border:0;background:none;padding:0 4px;letter-spacing:inherit}
#line button.on{background:#ffe27a}
nav button{font-size:16px;padding:8px 12px;margin:4px}

button{box-shadow:0 6px 0 #2f6f68,0 10px 14px #0003;transform:translateY(0);transition:transform .1s,box-shadow .1s}
button:active{transform:translateY(5px);box-shadow:0 1px 0 #2f6f68,0 2px 4px #0003}
@keyframes flip{from{transform:perspective(600px) rotateX(-90deg);opacity:0}to{transform:perspective(600px) rotateX(0);opacity:1}}
#line button{background:#fff;border:2px solid #2f6f68;padding:0 10px;margin:6px 2px;animation:flip .5s backwards}
#line button.on{background:#ffe27a}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
<div id="line"></div>
<nav>
<button id="back">Back</button><button id="next">Next</button>
<button id="hear">Hear sentence</button><button id="split">Show word parts</button>
<button id="small">Smaller text</button><button id="big">Bigger text</button>
<span id="where"></span>
</nav>
<script>
const data = __DATA__;
let i = 0, parts = false, size = 32;
const $ = id => document.getElementById(id);
function say(t, el) {
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(t);
  u.lang = "en-US"; u.rate = 0.7;
  document.querySelectorAll(".on").forEach(x => x.classList.remove("on"));
  if (el) { el.classList.add("on"); u.onend = () => el.classList.remove("on"); }
  speechSynthesis.speak(u);
}
function show() {
  $("line").replaceChildren();
  data[i].forEach(x => {
    const b = document.createElement("button");
    b.textContent = parts ? x.parts : x.w;
    b.onclick = () => say(x.w, b);
    $("line").append(b, " ");
  });
  $("where").textContent = (i + 1) + " of " + data.length;
}
$("back").onclick = () => { speechSynthesis.cancel(); i = Math.max(i - 1, 0); show(); };
$("next").onclick = () => { speechSynthesis.cancel(); i = Math.min(i + 1, data.length - 1); show(); };
$("hear").onclick = () => say(data[i].map(x => x.w).join(" "));
$("split").onclick = () => { parts = !parts; $("split").textContent = parts ? "Show whole words" : "Show word parts"; show(); };
$("small").onclick = () => { size = Math.max(size - 4, 24); $("line").style.fontSize = size + "px"; };
$("big").onclick = () => { size = Math.min(size + 4, 48); $("line").style.fontSize = size + "px"; };
show();
</script>
"""
components.html(PAGE.replace("__DATA__", json.dumps(sentences).replace("<", "\\u003c")),
                height=600, scrolling=True)