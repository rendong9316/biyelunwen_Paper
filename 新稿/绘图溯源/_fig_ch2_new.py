# -*- coding: utf-8 -*-
"""第2章插图（新稿）：两种布设的几何、群距离模型与 ADS-B 场景。

数据来源
  - 站点/波束参数：single_target_with-turn/config/simulation_params_oracle.m（近共视）
                   single_target_with-turn/config/params_coverage_online.m（覆盖互补）；
                   覆盖互补的波束中心 83.533/88.770 由 _analysis/diag_coverage_geometry.m 实测输出
  - 一般量测几何：文稿撰写/开题报告.docx 图4-1（h0、h1、hs 与 r0、r1、rs）
  - 场景航迹：data/adsb_ns/scene_fr24_all.csv（adsb_ns_all，57 条航迹 / 2033 帧）

产出
  Pictures/fig2_1_layout.png        两种布设的平面几何（扇区、距离窗、走廊）
  Pictures/fig2_2_group_range.png   一般双基地量测几何（h0、h1 与直达波 hs）
  Pictures/fig2_3_density.png       由 _fig_scene_and_registration.py 生成覆盖状态统计
  Pictures/fig2_4_tracks.png        航迹平面分布与覆盖分段

复现：
  cd 格式排版
  python 新稿/绘图溯源/_fig_ch2_new.py
"""
import os
import csv
import math
import datetime as dt

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import Polygon

_c = ["SimHei", "Microsoft YaHei", "SimSun"]
_a = {f.name for f in fm.fontManager.ttflist}
FONT = next((f for f in _c if f in _a), "DejaVu Sans")
plt.rcParams["font.sans-serif"] = [FONT]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10

BASE = r"D:/Desktop/毕设相关/AAA毕业论文撰写"
OUT = os.path.join(BASE, "格式排版", "新稿", "Pictures")
SCENE = os.path.join(BASE, "文稿撰写", "data", "adsb_ns", "scene_fr24_all.csv")
os.makedirs(OUT, exist_ok=True)

R_E = 6371.0
C_RED, C_BLUE, C_GREEN, C_ORANGE, C_GRAY = "#c0392b", "#2471a3", "#1e8449", "#d68910", "#7f8c8d"

NEAR = dict(r1=(105.25, 30.15), t1=(101.25, 31.15), c1=93.0,
            r2=(105.25, 30.15), t2=(101.25, 29.15), c2=93.0, half=22.5)
COMP = dict(r1=(92.50, 31.45), t1=(88.50, 31.45), c1=83.533,
            r2=(92.50, 31.45), t2=(88.61, 29.46), c2=92.733, half=7.5)
RMIN, RMAX = 1000.0, 2000.0


def bearing(lo1, la1, lo2, la2):
    p1, p2 = math.radians(la1), math.radians(la2)
    dl = math.radians(lo2 - lo1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.atan2(x, y)) % 360.0


def chord(lo1, la1, lo2, la2):
    p1, p2 = math.radians(la1), math.radians(la2)
    dl = math.radians(lo2 - lo1)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_E * math.sin(math.asin(min(1.0, math.sqrt(a))))


def dest(lo, la, az, d):
    br = math.radians(az)
    p1, l1 = math.radians(la), math.radians(lo)
    dr = d / R_E
    p2 = math.asin(math.sin(p1) * math.cos(dr) + math.cos(p1) * math.sin(dr) * math.cos(br))
    l2 = l1 + math.atan2(math.sin(br) * math.sin(dr) * math.cos(p1),
                         math.cos(dr) - math.sin(p1) * math.sin(p2))
    return math.degrees(l2), math.degrees(p2)


def sector(lo, la, az, half, r1=RMIN, r2=RMAX, n=60):
    pts = [dest(lo, la, az - half + 2 * half * k / n, r1) for k in range(n + 1)]
    pts += [dest(lo, la, az + half - 2 * half * k / n, r2) for k in range(n + 1)]
    return pts


def arc(lo1, la1, lo2, la2):
    p1, p2 = math.radians(la1), math.radians(la2)
    dl = math.radians(lo2 - lo1)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_E * math.asin(min(1.0, math.sqrt(a)))


def in_view(lo, la, st, half):
    az = bearing(st[0], st[1], lo, la)
    d = arc(st[0], st[1], lo, la)
    return (abs((az - st[2] + 180) % 360 - 180) <= half) and (RMIN <= d <= RMAX)


def layout_panel(ax, cfg, title, alpha):
    rx = cfg["r1"]
    for key, col, tx_lab in (("r1", C_BLUE, "Tx1"), ("r2", C_GREEN, "Tx2")):
        cd = cfg["c1"] if key == "r1" else cfg["c2"]
        ax.add_patch(Polygon(sector(rx[0], rx[1], cd, cfg["half"]), closed=True,
                             fc=col, alpha=alpha, ec=col, lw=0.9))
        tx = cfg["t1"] if key == "r1" else cfg["t2"]
        ax.plot(*tx, "s", color=C_RED, ms=5.5, zorder=5)
        ax.plot([tx[0], rx[0]], [tx[1], rx[1]], "--", color=C_RED, lw=0.9)
        dy = 7 if key == "r1" else -13
        ax.annotate(tx_lab, tx, textcoords="offset points", xytext=(-20, dy),
                    color=C_RED, fontsize=9)
    ax.plot(*rx, "^", color="#111111", ms=9, zorder=7)
    ax.annotate("Rx", rx, textcoords="offset points", xytext=(6, 6), color="#111111", fontsize=10, fontweight="bold")
    ax.set_xlabel("经度 / °E")
    ax.set_ylabel("纬度 / °N")
    ax.text(0.5, -0.20, title, transform=ax.transAxes, ha="center", va="top", fontsize=10.5)
    ax.grid(ls=":", color="0.85")


def fig2_1():
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.9))

    layout_panel(axes[0], NEAR, "(a) 近共视布设（单接收站共用宽波束）", 0.16)
    axes[0].set_xlim(98, 127)
    axes[0].set_ylim(22, 38)

    layout_panel(axes[1], COMP, "(b) 覆盖互补布设（单接收站双波束错开指向）", 0.20)
    for lat in (30.36, 31.64):
        axes[1].axhline(lat, color="0.35", lw=0.8, ls=(0, (4, 3)))
    axes[1].plot([107.4, 107.4], [28.28, 33.66], color="0.35", lw=1.0)
    axes[1].annotate("走廊 107.4°E", (107.4, 33.66), textcoords="offset points",
                     xytext=(-54, 2), fontsize=9, color="0.3")
    axes[1].annotate("共视 142 km", (107.4, 31.0), textcoords="offset points",
                     xytext=(8, -3), fontsize=8.5, color="0.3")
    axes[1].text(111.6, 32.7, "仅链路 1 覆盖", fontsize=9, color=C_BLUE, ha="center")
    axes[1].text(111.6, 29.4, "仅链路 2 覆盖", fontsize=9, color=C_GREEN, ha="center")
    axes[1].set_xlim(84, 114)
    axes[1].set_ylim(27, 35)

    fig.tight_layout()
    fig.subplots_adjust(bottom=0.20)
    fig.savefig(os.path.join(OUT, "fig2_1_layout.png"), dpi=220, facecolor="white")
    plt.close(fig)
    print("  -> fig2_1_layout.png")


def fig2_2():
    fig, ax = plt.subplots(figsize=(10.8, 6.6))
    ax.set_xlim(0, 10.8)
    ax.set_ylim(-1.0, 6.8)
    ax.axis("off")

    ground, ion = 0.8, 4.6
    tx, rx, target = 1.0, 4.1, 9.4
    p0, p1, ps = (tx + target) / 2, (rx + target) / 2, (tx + rx) / 2
    black = "#111111"

    ax.plot([0.45, 10.25], [ground, ground], color=black, lw=1.5)
    ax.text(10.2, ground - 0.18, "地面", ha="right", va="top", fontsize=9)
    ax.plot([0.45, 10.25], [ion, ion], color=black, lw=1.0, ls=(0, (6, 3)))
    ax.text(0.55, ion + 0.13, "电离层等效反射面", fontsize=10, va="bottom")

    ax.plot([tx, p0, target], [ground, ion, ground], color=black, lw=1.8)
    ax.plot([rx, p1, target], [ground, ion, ground], color=black, lw=1.6,
            ls=(0, (5, 2)))
    ax.plot([tx, ps, rx], [ground, ion, ground], color=black, lw=1.2,
            ls=(0, (1, 2)))
    for x in (p0, p1):
        ax.plot(x, ion, "s", ms=7, mfc="white", mec=black, mew=1.2)
    ax.plot(ps, ion, "o", ms=6, mfc="white", mec=black, mew=1.1)
    ax.plot(tx, ground, "^", ms=11, color=black)
    ax.plot(rx, ground, "v", ms=11, color=black)
    ax.plot(target, ground, "o", ms=9, color=black)

    ax.text(tx, ground + 0.16, "照射源 Tx", ha="center", fontsize=10)
    ax.text(rx, ground + 0.16, "接收站 Rx", ha="center", fontsize=10)
    ax.text(target, ground + 0.78, r"目标 $(x,y,v_x,v_y)$", ha="center", fontsize=10)
    ax.text(p0 + 0.10, ion + 0.15, r"$P_0$", fontsize=10)
    ax.text(p1 + 0.10, ion + 0.15, r"$P_1$", fontsize=10)
    ax.text(ps + 0.08, ion + 0.15, r"$P_s$", fontsize=10)

    for x, label in ((ps, r"$h_s$"), (p0, r"$h_0$"), (p1, r"$h_1$")):
        ax.annotate("", xy=(x, ion), xytext=(x, ground),
                    arrowprops=dict(arrowstyle="<->", color=black, lw=0.9,
                                    linestyle="--", shrinkA=2, shrinkB=2))
        ax.text(x + 0.12, (ground + ion) / 2, label, fontsize=11, va="center")

    def dimension(xa, xb, y, label, label_y):
        ax.annotate("", xy=(xb, y), xytext=(xa, y),
                    arrowprops=dict(arrowstyle="<->", color=black, lw=0.9,
                                    shrinkA=0, shrinkB=0))
        ax.text((xa + xb) / 2, label_y, label, ha="center", va="center",
                fontsize=10, bbox=dict(fc="white", ec="none", pad=1.0))

    for x in (tx, rx, target):
        ax.plot([x, x], [ground - 0.03, -0.82], color="0.55", lw=0.7, ls=":")
    dimension(tx, rx, 0.43, r"基线 $L_b$", 0.26)
    dimension(rx, target, 0.04, r"$\rho_1$", -0.12)
    dimension(tx, target, -0.38, r"$\rho_0$", -0.58)

    ax.text(3.65, 3.35, r"$r_s$", fontsize=10, ha="center",
            bbox=dict(fc="white", ec="none", pad=1.0))
    ax.text(1.95, 2.10, r"$r_0$", fontsize=11, ha="center",
            bbox=dict(fc="white", ec="none", pad=1.0))
    ax.text(7.72, 2.75, r"$r_1$", fontsize=11, ha="center",
            bbox=dict(fc="white", ec="none", pad=1.0))
    ax.text(3.05, 4.08, "直达波参考", fontsize=9, ha="center", color="0.25")

    ax.text(0.55, 6.42,
            r"$R_g=2r_0+2r_1=\sqrt{\rho_0^2+4h_0^2}+\sqrt{\rho_1^2+4h_1^2}$",
            fontsize=12)
    ax.text(0.55, 5.98, r"$R_s=2r_s=\sqrt{L_b^2+4h_s^2}$", fontsize=11)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_2_group_range.png"), dpi=200, facecolor="white")
    plt.close(fig)
    print("  -> fig2_2_group_range.png")


def read_scene():
    rows = []
    with open(SCENE, encoding="utf-8-sig") as f:
        for r in csv.reader(f):
            if len(r) >= 11:
                rows.append(dict(icao=r[0], lat=float(r[1]), lon=float(r[2]),
                                 gs_kt=float(r[5]) if r[5] else 0.0,
                                 t=dt.datetime.strptime(r[10][:19], "%Y-%m-%d %H:%M:%S")))
    return rows


def fig2_3(rows):
    times = sorted({r["t"] for r in rows})
    idx = {t: i for i, t in enumerate(times)}
    cnt_all = [0] * len(times)
    cnt1 = [0] * len(times)
    cnt2 = [0] * len(times)
    for r in rows:
        i = idx[r["t"]]
        cnt_all[i] += 1
        cnt1[i] += int(in_view(r["lon"], r["lat"], (COMP["r1"][0], COMP["r1"][1], COMP["c1"]), COMP["half"]))
        cnt2[i] += int(in_view(r["lon"], r["lat"], (COMP["r2"][0], COMP["r2"][1], COMP["c2"]), COMP["half"]))

    fig, ax = plt.subplots(figsize=(9.6, 3.6))
    ax.plot(times, cnt_all, color="0.55", lw=0.9, label="场景内目标数")
    ax.plot(times, cnt1, color=C_BLUE, lw=0.9, label="落入 R1 视场")
    ax.plot(times, cnt2, color=C_GREEN, lw=0.9, label="落入 R2 视场")
    ax.set_ylabel("目标数")
    ax.set_xlabel("UTC 时刻")
    ax.grid(ls=":", color="0.88")
    ax.legend(loc="upper right", fontsize=9, framealpha=0.9)
    ax.set_title("adsb_ns_all：57 条航迹、2 033 帧的同时在场目标数", fontsize=10.5)
    fig.autofmt_xdate(rotation=0, ha="center")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_3_density.png"), dpi=200, facecolor="white")
    plt.close(fig)
    print("  -> fig2_3_density.png")
    return np.mean(cnt_all), np.max(cnt_all), np.mean(cnt1), np.mean(cnt2)


def fig2_4(rows):
    fig, ax = plt.subplots(figsize=(7.6, 5.4))
    by = {}
    for r in rows:
        by.setdefault(r["icao"], []).append(r)
    n_only1 = n_only2 = n_both = n_none = 0
    for icao, pts in by.items():
        pts.sort(key=lambda r: r["t"])
        ax.plot([p["lon"] for p in pts], [p["lat"] for p in pts], color="0.82", lw=0.7, zorder=1)
        for p in pts:
            v1 = in_view(p["lon"], p["lat"], (COMP["r1"][0], COMP["r1"][1], COMP["c1"]), COMP["half"])
            v2 = in_view(p["lon"], p["lat"], (COMP["r2"][0], COMP["r2"][1], COMP["c2"]), COMP["half"])
            if v1 and v2:
                ax.plot(p["lon"], p["lat"], ".", ms=2.4, color="#8e44ad", zorder=3)
                n_both += 1
            elif v1:
                ax.plot(p["lon"], p["lat"], ".", ms=2.4, color=C_BLUE, zorder=3)
                n_only1 += 1
            elif v2:
                ax.plot(p["lon"], p["lat"], ".", ms=2.4, color=C_GREEN, zorder=3)
                n_only2 += 1
            else:
                n_none += 1
    ax.text(106.0, 35.2, "链路 1 覆盖带（北）", color=C_BLUE, fontsize=9.5)
    ax.text(106.0, 26.4, "链路 2 覆盖带（南）", color=C_GREEN, fontsize=9.5)
    ax.set_xlim(103, 114)
    ax.set_ylim(25, 36)
    ax.set_xlabel("经度 / °E")
    ax.set_ylabel("纬度 / °N")
    ax.grid(ls=":", color="0.9")
    ax.set_title("航迹点按覆盖状态着色：蓝仅链路 1、绿仅链路 2、紫双源共视", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig2_4_tracks.png"), dpi=220, facecolor="white")
    plt.close(fig)
    print("  -> fig2_4_tracks.png  (仅链路1 %d / 仅链路2 %d / 共视 %d / 视场外 %d)"
          % (n_only1, n_only2, n_both, n_none))


if __name__ == "__main__":
    fig2_1()
    fig2_2()
    rows = read_scene()
    # 图 2-3 由独立脚本生成，避免覆盖当前采用的覆盖状态统计图。
    fig2_4(rows)
