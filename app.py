import json
import time
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import streamlit as st

DATA = Path("samples.json")  # lip coordinates only, never video
WORDS = {"water": "💧", "toilet": "🚽", "hurt": "🤕", "help": "🙋", "food": "🍎", "sleep": "😴"}
SECONDS, STEPS, NEEDED = 2.5, 30, 5
FaceMesh = mp.solutions.face_mesh
LIPS = sorted({i for edge in FaceMesh.FACEMESH_LIPS for i in edge})


def load():
    return json.loads(DATA.read_text()) if DATA.exists() else {}


def save(word, seq):
    data = load()
    data.setdefault(word, []).append(seq.tolist())
    DATA.write_text(json.dumps(data))


def normalise(lm, w, h):
    """Remove head position, tilt and distance from the camera."""
    pts = np.array([(p.x * w, p.y * h) for p in lm])
    eyes = pts[263] - pts[33]
    dist = np.linalg.norm(eyes)
    c, s = eyes / dist
    lips = pts[LIPS] - pts[LIPS].mean(axis=0)
    return (lips @ np.array([[c, -s], [s, c]]) / dist).ravel()


def tidy(frames):
    """Cut still time at both ends and stretch to a fixed length."""
    a = np.array(frames)
    move = np.r_[0, np.linalg.norm(np.diff(a, axis=0), axis=1)]
    if move.max() < 0.04:  # tune if small movements are missed
        return None
    active = np.where(move > move.max() * 0.25)[0]
    a = a[max(active[0] - 2, 0): active[-1] + 3]
    old, new = np.linspace(0, 1, len(a)), np.linspace(0, 1, STEPS)
    return np.array([np.interp(new, old, col) for col in a.T]).T


def record():
    screen, note = st.empty(), st.empty()
    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        st.error("No camera found. Close other apps using it and try again.")
        return None
    frames = []
    try:
        with FaceMesh.FaceMesh(max_num_faces=1, refine_landmarks=True) as mesh:
            for label, length, keep in [("Get ready…", 1.5, False), ("🟢 Say it now!", SECONDS, True)]:
                note.subheader(label)
                end = time.time() + length
                while time.time() < end:
                    ok, img = cam.read()
                    if not ok:
                        break
                    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    screen.image(cv2.flip(rgb, 1), width=420)
                    found = mesh.process(rgb).multi_face_landmarks
                    if keep and found:
                        h, w = img.shape[:2]
                        frames.append(normalise(found[0].landmark, w, h))
    finally:
        cam.release()
    screen.empty()
    note.empty()
    seq = tidy(frames) if len(frames) >= 15 else None
    if seq is None:
        st.warning("I couldn't see the mouth moving. Face the camera in good light and try again.")
    return seq


def dtw(a, b):
    """Compare two movements even if one was slower."""
    cost = np.linalg.norm(a[:, None] - b[None], axis=2)
    t = np.full((len(a) + 1, len(b) + 1), np.inf)
    t[0, 0] = 0
    for i in range(len(a)):
        for j in range(len(b)):
            t[i + 1, j + 1] = cost[i, j] + min(t[i, j], t[i, j + 1], t[i + 1, j])
    return t[-1, -1]


def rank(seq, data):
    scores = {}
    for word, samples in data.items():
        d = sorted(dtw(seq, np.array(s)) for s in samples)
        scores[word] = np.mean(d[:3])
    return sorted(scores, key=scores.get)


st.set_page_config(page_title="My Words", page_icon="👄")
st.title("👄 My Words")
if not st.checkbox("I am the parent or guardian (or have their consent) to record this child's lip movements."):
    st.stop()

data = load()
play, teach, check = st.tabs(["Say a word", "Teach a word", "Grown-up check"])

with teach:
    word = st.selectbox("Word", list(WORDS), format_func=lambda x: f"{WORDS[x]} {x}")
    count = st.empty()
    if st.button("Record this word"):
        seq = record()
        if seq is not None:
            save(word, seq)
            data = load()
            st.success("Saved. Great job!")
    count.write(f"{len(data.get(word, []))} of {NEEDED} recordings")

with play:
    ready = {w: s for w, s in data.items() if len(s) >= NEEDED}
    if len(ready) < 2:
        st.info(f"Teach at least 2 words, {NEEDED} times each, to start.")
    else:
        if st.button("Start", type="primary"):
            seq = record()
            st.session_state.guess = None if seq is None else rank(seq, ready)[:3]
        if st.session_state.get("guess"):
            st.subheader("Which one did you say?")
            for col, w in zip(st.columns(3), st.session_state.guess):
                if col.button(f"{WORDS[w]} {w}", use_container_width=True):
                    st.session_state.chosen = w
                    st.session_state.guess = None
                    st.rerun()
            if st.button("None of these"):
                st.session_state.guess = None
                st.rerun()
        if st.session_state.get("chosen"):
            w = st.session_state.chosen
            st.markdown(f"# {WORDS[w]} {w}")

with check:
    st.write("Tests each recording against all the others to estimate accuracy.")
    if st.button("Run check"):
        hits, top3, total = 0, 0, 0
        for w, samples in data.items():
            for i, s in enumerate(samples):
                rest = {k: [x for j, x in enumerate(v) if not (k == w and j == i)] for k, v in data.items()}
                order = rank(np.array(s), {k: v for k, v in rest.items() if v})
                hits += order[0] == w
                top3 += w in order[:3]
                total += 1
        if len(data) < 2 or total < 4:
            st.info("Record at least 2 words, twice each, first.")
        else:
            st.write(f"First guess right: {hits}/{total}. In the top three: {top3}/{total}.")
    if st.button("Delete all recordings"):
        DATA.unlink(missing_ok=True)
        st.session_state.clear()
        st.rerun()