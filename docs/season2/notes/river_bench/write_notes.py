from rsolver import *
CPU=[l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0]
tree=tree_describe(build_tree(1000,2000,[0.5,1.0]),1000)
txt=open("notes_template.md").read().replace("@@CPU@@",CPU).replace("@@TREE@@",tree)
open("/home/claude/research_notes/Fullhouse season 2 poker research/river_solver_benchmark.md","w").write(txt)
