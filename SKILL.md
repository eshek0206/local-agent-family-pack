# Local Agent Family Pack

Make a small local model trustworthy: code does correctness, you do
judgement, the human decides. Five core skills max; checkers are
modules that run as tools, not prompt text.

Flow: Context Firewall retrieves evidence windows -> Doc Butler does
the work (needs_review instead of guessing) -> checkers flag problems
(claim / doc / slop, JSON flags you must not invent or drop) ->
Completion Gate verifies the finish report by code before anything
is called done. Trust checker gates which skills may run at all.

Each module has its own SKILL.md in modules/<name>/; read it before
running that module. Report checker results completely: every flag,
its evidence, and the question/fix it carries.
