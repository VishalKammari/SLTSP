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

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    min_detection_confidence=0.8,
    max_num_hands=1
)

# ================= LABEL MAP =================

labels_dict = {
    0:'A',1:'B',2:'C',3:'D',4:'E',5:'F',6:'G',7:'H',8:'I',9:'J',
    10:'K',11:'L',12:'M',13:'N',14:'O',15:'P',16:'Q',17:'R',
    18:'S',19:'T',20:'U',21:'V',22:'W',23:'X',24:'Y',25:'Z',
    26:'0',27:'1',28:'2',29:'3',30:'4',31:'5',32:'6',33:'7',
    34:'8',35:'9',36:' ',37:'.'
}

expected_features = 42

# ================= STATE =================

stabilization_buffer = []
word_buffer = ""
sentence = ""

last_registered_time = time.time()
registration_delay = 1.5

# ================= SPEECH =================

def speak_text(text):

    if text.strip() == "":
        return

    engine = pyttsx3.init('sapi5')
    engine.setProperty('rate',150)
    engine.setProperty('volume',1)

    engine.say(text)
    engine.runAndWait()
    engine.stop()

# ================= GUI =================

root = tk.Tk()
root.title("Sign Language to Speech")
root.geometry("1100x650")
root.configure(bg="#f8fafc")
root.resizable(False, False)

ACCENT = "#2563eb"
TEXT_MAIN = "#111827"
TEXT_SUB = "#6b7280"

# ================= VARIABLES =================

current_alphabet = StringVar(value="-")
current_word = StringVar(value="-")
current_sentence = StringVar(value="-")
is_paused = StringVar(value="False")

# ================= TITLE =================

title = Label(
    root,
    text="Sign Language to Speech",
    font=("Segoe UI",28,"bold"),
    fg=TEXT_MAIN,
    bg="#f8fafc"
)

title.pack(pady=25)

# ================= MAIN LAYOUT =================

container = Frame(root,bg="#f8fafc")
container.pack()

# ================= CAMERA =================

video_label = Label(
    container,
    bg="#e5e7eb",
    width=640,
    height=420
)

video_label.grid(row=0,column=0,padx=40)

# ================= INFO PANEL =================

info_frame = Frame(container,bg="#f8fafc")
info_frame.grid(row=0,column=1,sticky="n")

def info_row(title,var):

    frame = Frame(info_frame,bg="#f8fafc")
    frame.pack(anchor="w",pady=20)

    Label(
        frame,
        text=title,
        font=("Segoe UI",12),
        fg=TEXT_SUB,
        bg="#f8fafc"
    ).pack(anchor="w")

    Label(
        frame,
        textvariable=var,
        font=("Segoe UI",24,"bold"),
        fg=ACCENT,
        bg="#f8fafc"
    ).pack(anchor="w")

info_row("Alphabet",current_alphabet)
info_row("Word",current_word)
info_row("Sentence",current_sentence)

# ================= BUTTONS =================

button_frame = Frame(root,bg="#f8fafc")
button_frame.pack(pady=40)

def modern_btn(text,cmd):

    return Button(
        button_frame,
        text=text,
        command=cmd,
        font=("Segoe UI",12,"bold"),
        bg=ACCENT,
        fg="white",
        activebackground="#1d4ed8",
        relief="flat",
        padx=18,
        pady=8,
        cursor="hand2"
    )

def reset_sentence():

    global word_buffer,sentence

    word_buffer=""
    sentence=""

    current_word.set("-")
    current_sentence.set("-")
    current_alphabet.set("-")

def toggle_pause():

    if is_paused.get()=="False":
        is_paused.set("True")
        pause_btn.config(text="Resume")
    else:
        is_paused.set("False")
        pause_btn.config(text="Pause")

reset_btn = modern_btn("Reset",reset_sentence)
reset_btn.grid(row=0,column=0,padx=10)

pause_btn = modern_btn("Pause",toggle_pause)
pause_btn.grid(row=0,column=1,padx=10)

speak_btn = modern_btn(
    "Speak",
    lambda:speak_text(current_sentence.get())
)
speak_btn.grid(row=0,column=2,padx=10)

# ================= CAMERA =================

cap = cv2.VideoCapture(0)

cap.set(cv2.CAP_PROP_FRAME_WIDTH,640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)

# ================= FRAME PROCESS =================

def process_frame():

    global stabilization_buffer,word_buffer,sentence,last_registered_time

    ret,frame = cap.read()

    if not ret:
        root.after(10,process_frame)
        return

    if is_paused.get()=="True":
        show_frame(frame)
        root.after(10,process_frame)
        return

    frame_rgb = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)

    results = hands.process(frame_rgb)

    if results.multi_hand_landmarks:

        for hand_landmarks in results.multi_hand_landmarks:

            data_aux=[]
            x_=[]
            y_=[]

            for lm in hand_landmarks.landmark:
                x_.append(lm.x)
                y_.append(lm.y)

            for lm in hand_landmarks.landmark:
                data_aux.append(lm.x-min(x_))
                data_aux.append(lm.y-min(y_))

            if len(data_aux)<expected_features:
                data_aux.extend([0]*(expected_features-len(data_aux)))
            elif len(data_aux)>expected_features:
                data_aux=data_aux[:expected_features]

            prediction = model.predict([np.asarray(data_aux)])

            predicted_character = labels_dict[int(prediction[0])]

            stabilization_buffer.append(predicted_character)

            if len(stabilization_buffer)>30:
                stabilization_buffer.pop(0)

            if stabilization_buffer.count(predicted_character)>25:

                current_time = time.time()

                if current_time-last_registered_time>registration_delay:

                    last_registered_time=current_time

                    current_alphabet.set(predicted_character)

                    if predicted_character==' ':

                        if word_buffer.strip():

                            speak_text(word_buffer)

                            sentence+=word_buffer+" "

                            current_sentence.set(sentence.strip())

                        word_buffer=""
                        current_word.set("-")

                    elif predicted_character=='.':

                        if word_buffer.strip():

                            speak_text(word_buffer)

                            sentence+=word_buffer+"."

                            current_sentence.set(sentence.strip())

                        word_buffer=""
                        current_word.set("-")

                    else:

                        word_buffer+=predicted_character
                        current_word.set(word_buffer)

            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

    cv2.putText(
        frame,
        f"Alphabet: {current_alphabet.get()}",
        (10,50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0,255,255),
        2
    )

    show_frame(frame)

    root.after(10,process_frame)

# ================= SHOW FRAME =================

def show_frame(frame):

    img=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    img=Image.fromarray(img)

    imgtk=ImageTk.PhotoImage(image=img)

    video_label.imgtk=imgtk
    video_label.configure(image=imgtk)

# ================= START =================

process_frame()

root.mainloop()