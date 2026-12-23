"""Active interval of the human demonstration videos in the Agent-as-Policy dataset.

Usage:
  python3 demo_activity.py --ffmpeg /path/to/ffmpeg --out <csv> VIDEO[=FPS] ...

Each video is decoded to 64x36 grayscale with ffmpeg; the activity of frame i is
the mean absolute pixel difference from frame i-1. The activity is smoothed over
a 0.5 s window. The quiet level is the 10th percentile of the smoothed series and
the busy level its 90th percentile; a frame is active when the smoothed activity
exceeds quiet + 0.25 * (busy - quiet). The active interval runs from the first
active frame to the last. Dependencies: Python 3 standard library and an ffmpeg
binary. The videos are the reference demonstrations at
https://huggingface.co/datasets/Agent-as-Policy/agent-as-policy/tree/main/reference
"""
import argparse, csv, subprocess

def activity(ffmpeg, path):
    raw = subprocess.run([ffmpeg, '-v', 'error', '-i', path, '-vf', 'scale=64:36,format=gray',
                          '-f', 'rawvideo', '-'], check=True, capture_output=True).stdout
    n = 64 * 36
    frames = [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]
    d = [0.0] + [sum(abs(a - b) for a, b in zip(frames[i], frames[i - 1])) / n for i in range(1, len(frames))]
    return d

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ffmpeg', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--frac', type=float, default=0.25)
    ap.add_argument('videos', nargs='+')
    a = ap.parse_args()
    rows = []
    for spec in a.videos:
        path, fps = spec.rsplit('=', 1)
        fps = float(fps)
        d = activity(a.ffmpeg, path)
        w = max(1, int(round(fps / 2)))
        sm = [sum(d[max(0, i - w // 2): i + w // 2 + 1]) / len(d[max(0, i - w // 2): i + w // 2 + 1]) for i in range(len(d))]
        s = sorted(sm[1:])
        quiet, busy = s[int(0.10 * (len(s) - 1))], s[int(0.90 * (len(s) - 1))]
        thr = quiet + a.frac * (busy - quiet)
        act = [i for i in range(1, len(sm)) if sm[i] > thr]
        first, last = act[0], act[-1]
        rows.append(dict(video=path.split('/')[-1], fps=fps, frames=len(d), recording_s=round(len(d) / fps, 3),
                         quiet=round(quiet, 3), busy=round(busy, 3), threshold=round(thr, 3),
                         first_active_s=round(first / fps, 3), last_active_s=round(last / fps, 3),
                         active_s=round((last - first + 1) / fps, 3)))
    with open(a.out, 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\r\n'); wr.writeheader(); wr.writerows(rows)
    for r in rows: print(r)

if __name__ == '__main__':
    main()
