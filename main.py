import pickle
import cv2
import mediapipe as mp
import numpy as np
import pyttsx3
import tkinter as tk
from tkinter import StringVar, Label, Button, Frame
from PIL import Image, ImageTk
import time
import warnings

warnings.filterwarnings("ignore", category=UserWarning)

# ================= MODEL LOAD =================
model_dict = pickle.load(open('./model.p', 'rb'))
model = model_dict['model']

# ================= MEDIAPIPE =================
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
hands = mp_hands.Hands(static_image_mode=False, min_detection_confidence=0.5, max_num_hands=1)

# ================= LABEL MAP =================
labels_dict = {
    0:'A',1:'B',2:'C',3:'D',4:'E',5:'F',6:'G',7:'H',8:'I',9:'J',10:'K',11:'L',12:'M',
    13:'N',14:'O',15:'P',16:'Q',17:'R',18:'S',19:'T',20:'U',21:'V',22:'W',23:'X',24:'Y',
    25:'Z',26:'0',27:'1',28:'2',29:'3',30:'4',31:'5',32:'6',33:'7',34:'8',35:'9',
    36:' ',37:'.'
}

expected_features = 42

# ================= STATE =================
stabilization_buffer = []
stable_char = None
word_buffer = ""
sentence = ""
last_registered_time = time.time()
registration_delay = 1.5

# ================= SPEECH =================
def speak_text(text):
    engine = pyttsx3.init('sapi5')
    engine.setProperty('rate', 150)
    engine.setProperty('volume', 1.0)
    engine.say(text)
    engine.runAndWait()
    engine.stop()

# ================= GUI =================
root = tk.Tk()
root.title("Sign Language to Speech")
root.geometry("1350x700")
root.configure(bg="#0d0d0d")
root.resizable(False, False)

# Theme Colors
BG_MAIN = "#0d0d0d"
BG_CARD = "#161616"
ACCENT_GREEN = "#00ff9f"
ACCENT_BLUE = "#00c3ff"
ACCENT_PURPLE = "#a855f7"
ACCENT_RED = "#ff4d4d"
TEXT_SUB = "#9ca3af"

# GUI Variables
current_alphabet = StringVar(value="N/A")
current_word = StringVar(value="N/A")
current_sentence = StringVar(value="N/A")
is_paused = StringVar(value="False")

# ================= TITLE =================
title_label = Label(
    root,
    text="SIGN LANGUAGE → SPEECH",
    font=("Segoe UI", 32, "bold"),
    fg=ACCENT_GREEN,
    bg=BG_MAIN
)
title_label.pack(pady=20)

# ================= MAIN FRAME =================
main_frame = Frame(root, bg=BG_MAIN)
main_frame.pack(fill="both", expand=True, padx=30)

# ================= VIDEO =================
video_frame = Frame(main_frame, bg=BG_CARD, width=500, height=420)
video_frame.pack(side="left", padx=20, pady=20)
video_frame.pack_propagate(False)

video_label = tk.Label(video_frame, bg=BG_CARD)
video_label.pack(expand=True, fill="both", padx=10, pady=10)

# ================= INFO =================
info_frame = Frame(main_frame, bg=BG_MAIN)
info_frame.pack(side="right", padx=40, pady=20, anchor="n")

def info_block(title, variable, color):
    Label(info_frame, text=title, font=("Segoe UI", 18), fg=TEXT_SUB, bg=BG_MAIN).pack(anchor="w", pady=(20,5))
    Label(info_frame, textvariable=variable, font=("Segoe UI", 26, "bold"),
          fg=color, bg=BG_MAIN, wraplength=550, justify="left").pack(anchor="w")

info_block("Current Alphabet", current_alphabet, ACCENT_GREEN)
info_block("Current Word", current_word, ACCENT_BLUE)
info_block("Current Sentence", current_sentence, ACCENT_PURPLE)

# ================= BUTTON FUNCTIONS =================
def reset_sentence():
    global word_buffer, sentence
    word_buffer = ""
    sentence = ""
    current_word.set("N/A")
    current_sentence.set("N/A")
    current_alphabet.set("N/A")

def toggle_pause():
    if is_paused.get() == "False":
        is_paused.set("True")
        pause_button.config(text="Play")
    else:
        is_paused.set("False")
        pause_button.config(text="Pause")

# ================= BUTTONS =================
button_frame = Frame(root, bg=BG_MAIN)
button_frame.pack(pady=20)

def modern_button(parent, text, color, command):
    return Button(parent, text=text, command=command,
                  font=("Segoe UI", 16, "bold"),
                  bg=color, fg="black",
                  activebackground=color,
                  relief="flat", width=16, height=2,
                  cursor="hand2")

reset_btn = modern_button(button_frame, "Reset", ACCENT_RED, reset_sentence)
reset_btn.grid(row=0, column=0, padx=15)

pause_button = modern_button(button_frame, "Pause", ACCENT_BLUE, toggle_pause)
pause_button.grid(row=0, column=1, padx=15)

speak_button = modern_button(
    button_frame,
    "Speak Sentence",
    ACCENT_GREEN,
    lambda: speak_text(current_sentence.get())
)
speak_button.grid(row=0, column=2, padx=15)

# ================= CAMERA =================
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 400)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 300)

# ================= FRAME PROCESS =================
def process_frame():
    global stabilization_buffer, stable_char, word_buffer, sentence, last_registered_time

    ret, frame = cap.read()
    if not ret:
        root.after(10, process_frame)
        return

    if is_paused.get() == "True":
        show_frame(frame)
        root.after(10, process_frame)
        return

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(frame_rgb)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            data_aux, x_, y_ = [], [], []

            for lm in hand_landmarks.landmark:
                x_.append(lm.x)
                y_.append(lm.y)

            for lm in hand_landmarks.landmark:
                data_aux.append(lm.x - min(x_))
                data_aux.append(lm.y - min(y_))

            if len(data_aux) < expected_features:
                data_aux.extend([0]*(expected_features-len(data_aux)))
            elif len(data_aux) > expected_features:
                data_aux = data_aux[:expected_features]

            prediction = model.predict([np.asarray(data_aux)])
            predicted_character = labels_dict[int(prediction[0])]

            stabilization_buffer.append(predicted_character)
            if len(stabilization_buffer) > 30:
                stabilization_buffer.pop(0)

            if stabilization_buffer.count(predicted_character) > 25:
                current_time = time.time()
                if current_time - last_registered_time > registration_delay:
                    last_registered_time = current_time
                    current_alphabet.set(predicted_character)

                    if predicted_character == ' ':
                        if word_buffer.strip():
                            speak_text(word_buffer)
                            sentence += word_buffer + " "
                            current_sentence.set(sentence.strip())
                        word_buffer = ""
                        current_word.set("N/A")

                    elif predicted_character == '.':
                        if word_buffer.strip():
                            speak_text(word_buffer)
                            sentence += word_buffer + "."
                            current_sentence.set(sentence.strip())
                        word_buffer = ""
                        current_word.set("N/A")

                    else:
                        word_buffer += predicted_character
                        current_word.set(word_buffer)

            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_drawing_styles.get_default_hand_landmarks_style(),
                mp_drawing_styles.get_default_hand_connections_style()
            )

    cv2.putText(frame, f"Alphabet: {current_alphabet.get()}",
                (10,30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)

    show_frame(frame)
    root.after(10, process_frame)

# ================= DISPLAY =================
def show_frame(frame):
    img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(img)
    img_tk = ImageTk.PhotoImage(image=img)
    video_label.imgtk = img_tk
    video_label.configure(image=img_tk)

# ================= START =================
process_frame()
root.mainloop()
