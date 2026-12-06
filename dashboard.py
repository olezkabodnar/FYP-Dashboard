# dashboard.py
# Live dashboard for the drone detector, runs on the laptop.
# It starts send_to_dashboard.py on the Pi over ssh and reads what the Pi prints.
# The Pi sends a line every 0.25 s with the score, f0 and the spectrum.
# The window shows a drone / no drone banner, a spectrogram and the score for the last 30 s.
#
# run: python dashboard.py

import subprocess

import matplotlib.pyplot as plt
import numpy as np

THRESHOLD = 9  
SECONDS_SHOWN = 30
LINES_PER_SECOND = 4  
COLUMNS = SECONDS_SHOWN * LINES_PER_SECOND

# start the detector on the Pi
pi = subprocess.Popen(["ssh", "pi", "cd fyp && .venv/bin/python -u send_to_dashboard.py"],
                      stdout=subprocess.PIPE, text=True)

# window with 3 parts: banner, spectrogram, score
plt.ion()
fig, (banner_ax, spec_ax, score_ax) = plt.subplots(3, 1, figsize=(11, 8),
                                                   gridspec_kw={"height_ratios": [1, 4, 2]})
banner_ax.axis("off")
banner = banner_ax.text(0.5, 0.5, "Starting the detector on the Pi...",
                        ha="center", va="center", fontsize=24, weight="bold")

spec_ax.set_ylabel("Frequency (Hz)")
picture = None  # made later, when the first line comes in

seconds_ago = np.arange(-COLUMNS + 1, 1) / LINES_PER_SECOND
scores = np.zeros(COLUMNS)
score_line, = score_ax.plot(seconds_ago, scores)
score_ax.axhline(THRESHOLD, color="red", linestyle="--")
score_ax.set_xlim(-SECONDS_SHOWN, 0)
score_ax.set_ylim(0, 30)
score_ax.set_xlabel("Seconds ago")
score_ax.set_ylabel("Score (dB)")
plt.show()

# read the Pi output line by line and update the window
for line in pi.stdout:
    parts = line.split()
    time_text = parts[0]
    score = float(parts[1])
    f0 = int(parts[2])
    # parts[3] is the time in ms, I don't show it here
    spectrum = np.array([float(x) for x in parts[4:]])

    # banner
    if score >= THRESHOLD:
        banner.set_text(f"{time_text}   DRONE   (f0 {f0} Hz)")
        banner.set_backgroundcolor("tomato")
    else:
        banner.set_text(f"{time_text}   NO DRONE")
        banner.set_backgroundcolor("lightgreen")

    # spectrogram - new column goes in on the right, oldest one drops off
    if picture is None:
        # fill it with the lowest value first so it starts dark
        spectrogram = np.full((len(spectrum), COLUMNS), spectrum.min())
        picture = spec_ax.imshow(spectrogram, origin="lower", aspect="auto", cmap="magma",
                                 interpolation="nearest", extent=[-SECONDS_SHOWN, 0, 0, 8000])
    spectrogram = np.hstack([spectrogram[:, 1:], spectrum[:, None]])
    picture.set_data(spectrogram)
    # colour range = min to max of what is on screen now
    picture.set_clim(spectrogram.min(), spectrogram.max())

    # score chart, goes higher than 30 if needed
    scores = np.append(scores[1:], score)
    score_line.set_ydata(scores)
    score_ax.set_ylim(0, max(30, scores.max() + 5))

    plt.pause(0.01)  # redraw
    if not plt.fignum_exists(fig.number):
        break  # window closed

# stop the script on the Pi
pi.terminate()
print("Stopped.")
