# Rules of the artifact itself

A guideline directory is judged by the same standard as the code it describes:

1. `templates/<role>.md` carries **signatures and fields only**. A body in any of them is a rejection
   (`GDL-BODY-01`): code is authored in IMPLEMENTING, from the contract the plan carries. Bodies are
   allowed in `examples/` only.
2. Rule identifiers are stable and unique per kind. Removing or renumbering one is a breaking change for
   every plan that cited it.
3. The example must compile in a project generated from `planning.json` — the guideline eval builds that
   project and runs `go build ./...` on the example.
4. Every path mentioned anywhere in the directory must match a `kinds[].path` pattern in
   `planning.json`. A guideline that names a path the layout does not have is a rejection
   (`GDL-PATH-01`).
5. `guideline.md` names the kind on its first heading (`# aggregate`) and the kind must exist in
   `planning.json` (`GDL-KIND-01`).
6. `guideline.md` stays short (≤ 40 lines): it is the entry point, not a second copy of the directory.
7. Every sibling file is listed in `## Contents`, and every file listed there exists (`GDL-INDEX-01`).
