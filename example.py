
import tkinter as tk
import serial

PORT = "COM11"
BAUD = 115200

ser = serial.Serial(PORT, BAUD, timeout=0.05)

root = tk.Tk()
root.title("Wrist Rehabilitation Monitor")
root.geometry("1000x600")
root.configure(bg="#101820")

title = tk.Label(
    root,
    text="wrist motion",
    font=("Arial", 24, "bold"),
    fg="white",
    bg="#101820"
)
title.pack(pady=45)

display = tk.Label(
    root,
    text="WAITING",
    font=("Arial", 76, "bold"),
    fg="white",
    bg="#101820"
)
display.pack(expand=True)

def update_display():
    line = ser.readline().decode(
        "utf-8", errors="ignore"
    ).strip()

    if line == "FLEXION":
        display.config(text="FLEXION", fg="#36D399")

    elif line == "EXTENSION":
        display.config(text="EXTENSION", fg="#60A5FA")

    elif line == "NEUTRAL":
        display.config(text="NEUTRAL", fg="white")

    root.after(20, update_display)

root.after(100, update_display)
root.mainloop()
