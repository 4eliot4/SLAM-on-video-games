"""Plot an executed GT-selection regression, not a SLAM improvement."""
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/vision-cut-audit-mpl")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
data = json.loads((HERE.parent / "results/boundary_regression.json").read_text())
case = next(r for r in data["cases"] if r["clip"] == "clipD2" and r["fixture_first_after_frame_1based"] == 451)
correct = case["corrected_after_path_game_units"]
extra = case["wrongly_added_jump_game_units"]
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "svg.fonttype": "none"})
fig, ax = plt.subplots(figsize=(10, 4.6))
fig.subplots_adjust(left=.25, right=.96, top=.7, bottom=.22)
ax.barh([1,0], [correct,correct], height=.45, color="#0077BB", label="Within-player path")
ax.barh(1,extra,left=correct,height=.45,color="#EE7733",label="Wrong-player switch gap")
ax.set_yticks([1,0],["Original time-based split", "Player-preserving split"])
ax.tick_params(axis="y",length=0,pad=12)
ax.set_xlim(0,5500)
ax.set_ylim(-.5,1.65)
ax.set_xlabel("Second-segment GT path length (game units)")
ax.xaxis.grid(True,alpha=.15)
ax.set_axisbelow(True)
ax.text(correct+extra/2,1.35,f"+{extra:,.1f} units  (+{case['denominator_inflation_pct']:.1f}%)",ha="center",fontsize=11,color="#9C4E1C")
ax.text(correct+extra+80,1,f"{correct+extra:,.1f}",va="center",fontsize=10)
ax.text(correct+80,0,f"{correct:,.1f}",va="center",fontsize=10)
fig.suptitle("Keep each player's ground truth in its own segment",x=.04,ha="left",y=.98,fontsize=16)
fig.text(.04,.86,"Real D2 GT; software fixture split before frame 451 at 15 fps",fontsize=11)
fig.legend(loc="lower left",bbox_to_anchor=(.24,.04),ncol=2,frameon=False,fontsize=10)
fig.text(.04,.015,"Data-preparation regression only. No CS2 video detection or new SLAM run was evaluated.",fontsize=9,color="#444444")
fig.savefig(HERE/"boundary_selection.png",dpi=450)
fig.savefig(HERE/"boundary_selection.svg")
svg_path = HERE/"boundary_selection.svg"
svg_path.write_text("\n".join(line.rstrip() for line in svg_path.read_text().splitlines())+"\n")
plt.close(fig)
