import json
import os
import tempfile

import cv2
import mediapipe as mp
import numpy as np
import streamlit as st

WORDS = {"water": "💧", "toilet": "🚽", "hurt": "🤕", "help": "🙋", "food": "🍎", "sleep": "😴"}
STEPS, NEEDED, TYPES = 30, 5, ["mp4", "mov", "webm"]
FaceMesh = mp.solutions.face_mesh
LIPS = sorted({i for edge in FaceMesh.FACEMESH_LIPS for i in edge})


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


def read_video(upload):
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(upload.name)[1]) as f:
        f.write(upload.getvalue())
    frames = []
    try:
        cam = cv2.VideoCapture(f.name)
        with FaceMesh.FaceMesh(max_num_faces=1, refine_landmarks=True) as mesh:
            for _ in range(150):  # about 5 seconds
                ok, img = cam.read()
                if not ok:
                    break
                found = mesh.process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).multi_face_landmarks
                if found:
                    h, w = img.shape[:2]
                    frames.append(normalise(found[0].landmark, w, h))
        cam.release()
    finally:
        os.remove(f.name)  # the video is not kept
    return tidy(frames) if len(frames) >= 15 else None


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
    scores = {w: np.mean(sorted(dtw(seq, np.array(s)) for s in v)[:3]) for w, v in data.items()}
    return sorted(scores, key=scores.get)


def label(w):
    return f"{WORDS[w]} {w}"


st.set_page_config(page_title="My Words", page_icon="👄")
st.title("👄 My Words")
if not st.checkbox("I am the parent or guardian (or have their consent). I agree to send short videos "
                   "of the child to this app's server for processing."):
    st.stop()

data = st.session_state.setdefault("data", {})  # private to this visit
teach, play, grown = st.tabs(["1. Teach words", "2. Say a word", "Grown-ups"])

with grown:
    saved = st.file_uploader("Load earlier recordings", type="json")
    if saved and st.button("Load"):
        data.clear()
        data.update(json.load(saved))
        st.success("Loaded.")
    if st.button("Delete all recordings"):
        data.clear()
        st.session_state.pop("guess", None)

with teach:
    word = st.selectbox("Word", list(WORDS), format_func=label)
    with st.form("teach", clear_on_submit=True):
        clips = st.file_uploader("Add 2 to 3 second videos, saying the word once in each",
                                 type=TYPES, accept_multiple_files=True)
        if st.form_submit_button("Save videos") and clips:
            good = 0
            with st.spinner("Reading lips…"):
                for clip in clips:
                    seq = read_video(clip)
                    if seq is not None:
                        data.setdefault(word, []).append(seq.tolist())
                        good += 1
            st.write(f"Saved {good} of {len(clips)}. Unsaved videos had no clear face or mouth movement.")
    for w, v in data.items():
        st.write(f"{label(w)}: {len(v)} recordings")

with play:
    ready = {w: v for w, v in data.items() if len(v) >= NEEDED}
    if len(ready) < 2:
        st.info(f"Teach at least 2 words, {NEEDED} times each, to start.")
    else:
        with st.form("say", clear_on_submit=True):
            clip = st.file_uploader("Video of the child saying one word", type=TYPES)
            if st.form_submit_button("Guess the word") and clip:
                seq = read_video(clip)
                st.session_state.guess = None if seq is None else rank(seq, ready)[:3]
                if seq is None:
                    st.warning("I couldn't see the mouth moving. Try again in good light.")
        if st.session_state.get("guess"):
            st.subheader("Which one did you say?")
            choice = st.radio("Pick one", st.session_state.guess, format_func=label, index=None)
            if choice:
                st.markdown(f"# {label(choice)}")

with grown:
    st.download_button("Save recordings to this device", json.dumps(data), "samples.json")