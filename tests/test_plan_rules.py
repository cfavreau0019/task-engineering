"""Rules 1 to 7: groups, planned work, prerequisites, state, criteria and gates."""

from support import (REMOVE, STAGES, HelperTestCase, advisory, code, edited, judge, leaf,
                     make_plan, review, sample_plan, task, with_tasks, without_criteria)


SCORE_ALONE = judge("score.style")
del SCORE_ALONE["requirements"]


class ValidPlans(HelperTestCase):
    CASES = {
        "single leaf": [leaf("only")],
        "nested groups": [task("outer"), task("inner", parent="outer"), leaf("deep", parent="inner")],
        "child before its parent": [leaf("child", parent="group"), task("group")],
        "prerequisite of a group": [leaf("base"), task("outer", depends_on=["base"]),
                                    task("inner", parent="outer"), leaf("deep", parent="inner")],
        "dependency on a group": [task("group"), leaf("one", parent="group"),
                                  leaf("two", parent="group"), leaf("next", depends_on=["group"])],
        # "edit" may stay without a gate because "remove" doesn't wait for it.
        "isolated state branches": [leaf("save"), advisory("edit", state_from="save"),
                                    advisory("remove", state_from="save")],
        "state from a prerequisite": [leaf("save"),
                                      leaf("edit", state_from="save", depends_on=["save"])],
        "same prerequisite twice": [leaf("base"), task("group", depends_on=["base"]),
                                    leaf("child", parent="group", depends_on=["base"])],
        "diamond": [leaf("top"), leaf("left", depends_on=["top"]), leaf("right", depends_on=["top"]),
                    leaf("end", depends_on=["left", "right"])],
        "only advisory criteria": [advisory("looks"), task("score", judge("score.style"))],
        "score without requirements": [task("score", SCORE_ALONE)],
    }

    def test_valid_at_both_stages(self):
        for name, tasks in self.CASES.items():
            workspace = self.workspace(make_plan(*tasks))
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    self.assert_valid(workspace, stage)


class PlannedWork(HelperTestCase):
    def test_planned_tasks_are_reported(self):
        cases = {
            "planned leaf": [leaf("now"), task("later", status="planned")],
            "with criteria": [leaf("now"), leaf("later", status="planned")],
            "depends on active work": [leaf("now"),
                                       task("later", status="planned", depends_on=["now"])],
            "in an active group": [task("group"), leaf("now", parent="group"),
                                   task("later", parent="group", status="planned"),
                                   leaf("next", depends_on=["group"])],
            "alone in a group": [leaf("now"), task("group"),
                                 task("later", parent="group", status="planned")],
            # A planned task doesn't make its prerequisites need a gate.
            "waits for a leaf without a gate": [
                advisory("now"), task("later", status="planned", depends_on=["now"])],
            "continues from a leaf without a gate": [
                advisory("now"), task("later", status="planned", state_from="now")],
        }
        for name, tasks in cases.items():
            workspace = self.workspace(make_plan(*tasks))
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    self.assert_valid(workspace, stage, planned=["later"])

    def test_dependency_and_cycle_rules_skip_planned_tasks(self):
        plan = make_plan(leaf("now"),
                         task("first", status="planned", depends_on=["second"]),
                         task("second", status="planned", depends_on=["first"]))
        for stage in STAGES:
            with self.subTest(stage):
                self.assert_valid(self.workspace(plan), stage, planned=["first", "second"])

    def test_method_and_gate_rules_skip_planned_tasks(self):
        cases = {
            "code without requirements": {"criterion": [{"id": "later.ok", "description": "It works.",
                                                         "verification": "code"}]},
            "code with a pass mark": {"criterion": [code("later.ok", pass_mark=1.0)]},
            "review with a rubric": {"criterion": [review("later.ok", rubric="rubrics/quality.toml")]},
            "judge without a rubric": {"criterion": [{"id": "later.ok", "description": "A score.",
                                                      "verification": "judge"}]},
            "empty gate": {"gate": []},
            "gate with a review": {"criterion": [review("later.ok")], "gate": ["later.ok"]},
            "gate with a criterion of another task": {"gate": ["now.ok"]},
        }
        for name, fields in cases.items():
            workspace = self.workspace(make_plan(leaf("now"), task("later", status="planned", **fields)))
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    self.assert_valid(workspace, stage, planned=["later"])

    def test_requirements_of_planned_tasks_are_still_checked(self):
        for reference in ("nowhere:start", "spec:"):
            with self.subTest(reference):
                planned = task("later", code("later.ok", requirements=[reference]), status="planned")
                self.assert_invalid(self.workspace(make_plan(leaf("now"), planned)), "final",
                                    "reference", "later.ok")

    def test_everything_inside_a_planned_group_is_inactive(self):
        # Only "later" and "alone" say that they are planned. The report keeps
        # the order of the plan, which is neither alphabetical nor by group.
        plan = make_plan(task("inside", parent="later", status="active"), leaf("now"),
                         task("later", status="planned"), task("deep", parent="inner"),
                         task("inner", parent="later"), task("alone", status="planned"))
        for stage in STAGES:
            with self.subTest(stage):
                self.assert_valid(self.workspace(plan), stage,
                                  planned=["inside", "later", "deep", "inner", "alone"])

    def test_planned_tasks_still_need_valid_entries(self):
        cases = [
            ("field", "later", {"goal": ""}),
            ("field", "later", {"extra": 1}),
            ("field", "later", {"criterion": [code("later.ok", verification="manual")]}),
            ("id", "con", {"id": "con"}),
            ("id", "SETUP", {"id": "SETUP"}),
            ("id", "SETUP.ok", {"criterion": [code("SETUP.ok")]}),
            ("reference", "nowhere", {"parent": "nowhere"}),
            ("reference", "nowhere", {"depends_on": ["nowhere"]}),
            ("reference", "nowhere", {"state_from": "nowhere"}),
        ]
        plan = with_tasks(sample_plan(), task("later", status="planned"))
        for expected, item_id, change in cases:
            workspace = self.workspace(edited(plan, "later", **change))
            for stage in STAGES:
                with self.subTest(change=change, stage=stage):
                    ids = [] if expected == "field" else [item_id]
                    self.assert_invalid(workspace, stage, expected, *ids)

    def test_no_active_leaf(self):
        cases = {"planned leaf": [leaf("later", status="planned")],
                 "active group of planned leaves": [task("group"),
                                                    leaf("later", parent="group", status="planned")],
                 "planned group": [task("group", status="planned"), leaf("inside", parent="group")]}
        for name, tasks in cases.items():
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    self.assert_invalid(self.workspace(make_plan(*tasks)), stage, "dependency")


class StructureErrors(HelperTestCase):
    """Rules 1 to 4, which both stages apply. A fair second report is noted."""

    CASES = [
        # name, code, IDs, tasks, other codes that would be true as well
        ("missing parent", "reference", ["nowhere"], [leaf("a", parent="nowhere")], ()),
        ("missing dependency", "reference", ["nowhere"], [leaf("a", depends_on=["nowhere"])], ()),
        ("missing state source", "reference", ["nowhere"], [leaf("a", state_from="nowhere")], ()),
        ("group with criteria", "group", ["g"], [leaf("g"), leaf("a", parent="g")], ()),
        ("group with a gate", "group", ["g"], [task("g", gate=["a.ok"]), leaf("a", parent="g")],
         ("gate",)),
        ("group with state_from", "group", ["g"],
         [leaf("s"), task("g", state_from="s"), leaf("a", parent="g")], ()),
        ("group as state source", "group", ["g"],
         [task("g"), leaf("a", parent="g"), leaf("b", state_from="g")], ()),
        ("depends on itself", "dependency", ["a"], [leaf("a", depends_on=["a"])], ("cycle",)),
        ("state from itself", "dependency", ["a"], [leaf("a", state_from="a")], ("cycle",)),
        ("depends on its own group", "dependency", ["a"],
         [task("g"), leaf("a", parent="g", depends_on=["g"])], ("cycle",)),
        ("group depends on its own leaf", "dependency", ["a"],
         [task("g", depends_on=["a"]), leaf("a", parent="g")], ("cycle",)),
        ("depends on planned leaf", "dependency", ["later"],
         [leaf("later", status="planned"), leaf("a", depends_on=["later"])], ()),
        ("group depends on planned leaf", "dependency", ["later"],
         [leaf("later", status="planned"), task("g", depends_on=["later"]), leaf("a", parent="g")], ()),
        ("depends on planned group", "dependency", ["later"],
         [task("later", status="planned"), leaf("x", parent="later"),
          leaf("a", depends_on=["later"])], ()),
        ("depends on a leaf in a planned group", "dependency", ["x"],
         [task("later", status="planned"), leaf("x", parent="later", status="active"),
          leaf("a", depends_on=["x"])], ()),
        ("state from planned leaf", "dependency", ["later"],
         [leaf("later", status="planned"), leaf("a", state_from="later")], ()),
        ("depends on group without active leaves", "dependency", ["g"],
         [task("g"), leaf("x", parent="g", status="planned"), leaf("a", depends_on=["g"])], ()),
        ("parent loop", "cycle", ["g", "h"], [leaf("a"), task("g", parent="h"),
                                              task("h", parent="g")], ()),
        ("prerequisite loop", "cycle", ["a", "b", "c"],
         [leaf("a", depends_on=["b"]), leaf("b", depends_on=["c"]), leaf("c", depends_on=["a"])], ()),
        ("loop through state", "cycle", ["a", "b"],
         [leaf("a", state_from="b"), leaf("b", depends_on=["a"])], ()),
        # In these the written references form no loop. Expanding a group does.
        ("loop through a group's leaves", "cycle", ["a", "b"],
         [task("g"), leaf("a", parent="g", depends_on=["b"]), leaf("b", depends_on=["g"])], ()),
        ("loop through an inherited prerequisite", "cycle", ["a", "b"],
         [task("g", depends_on=["b"]), task("h", parent="g"), leaf("a", parent="h"),
          leaf("b", depends_on=["a"])], ()),
        ("loop through inheritance and state", "cycle", ["a", "b"],
         [task("g", depends_on=["b"]), leaf("a", parent="g"), leaf("b", state_from="a")], ()),
        ("loop between two groups", "cycle", ["a", "b"],
         [task("g"), leaf("a", parent="g", depends_on=["h"]),
          task("h"), leaf("b", parent="h", depends_on=["g"])], ()),
    ]

    def test_structure_errors_at_both_stages(self):
        for name, expected, ids, tasks, also in self.CASES:
            workspace = self.workspace(make_plan(*tasks))
            for stage in STAGES:
                with self.subTest(name, stage=stage):
                    self.assert_invalid(workspace, stage, expected, *ids, also=also)


class CriteriaAndGates(HelperTestCase):
    """Rules 5 to 7 and the verification methods, which only the final stage applies."""

    def assert_only_final_fails(self, plan, expected, *ids):
        workspace = self.workspace(plan)
        self.assert_invalid(workspace, "final", expected, *ids)
        self.assert_valid(workspace, "structure")

    def test_leaf_without_criteria(self):
        self.assert_only_final_fails(edited(sample_plan(), "quality", criterion=REMOVE),
                                     "criteria", "quality")

    def test_every_leaf_without_criteria_is_named(self):
        self.assert_only_final_fails(without_criteria(sample_plan()), "criteria",
                                     "setup", "save", "edit", "remove", "quality")

    def test_rules_for_each_verification_method(self):
        cases = [
            ("setup.ok", {"requirements": REMOVE}),
            ("setup.ok", {"rubric": "rubrics/quality.toml"}),
            ("setup.ok", {"pass_mark": 1.0}),
            ("quality.style", {"rubric": REMOVE}),
            ("quality.facts", {"rubric": REMOVE}),
            ("quality.facts", {"requirements": REMOVE}),
            ("quality.look", {"requirements": REMOVE}),
            ("quality.look", {"rubric": "rubrics/quality.toml"}),
            ("quality.look", {"pass_mark": 1.0}),
        ]
        for criterion_id, change in cases:
            with self.subTest(criterion_id, change=change):
                self.assert_only_final_fails(edited(sample_plan(), criterion_id, **change),
                                             "criteria", criterion_id)

    def test_empty_requirements(self):
        for criterion_id in ("setup.ok", "quality.facts", "quality.look"):
            with self.subTest(criterion_id):
                plan = edited(sample_plan(), criterion_id, requirements=[])
                self.assert_invalid(self.workspace(plan), "final", "criteria", criterion_id)

    def test_requirement_references(self):
        for criterion_id in ("setup.ok", "quality.facts", "quality.style", "quality.look"):
            for reference in ("nowhere:start", "spec", "spec:", ":start"):
                with self.subTest(criterion_id, reference=reference):
                    plan = edited(sample_plan(), criterion_id,
                                  requirements=["spec:quality", reference])
                    self.assert_only_final_fails(plan, "reference", criterion_id)

    def test_missing_document_is_named(self):
        plan = edited(sample_plan(), "setup.ok", requirements=["nowhere:start"])
        self.assert_invalid(self.workspace(plan), "final", "reference", "nowhere")

    def test_only_the_first_colon_splits_a_reference(self):
        plan = edited(sample_plan(), "setup.ok", requirements=["spec:saving: the basics"])
        self.assert_valid(self.workspace(plan), "final")

    def test_invalid_gates(self):
        cases = {
            "empty list": ([], "quality"),
            "review criterion": (["quality.facts", "quality.look"], "quality.look"),
            "judge without a pass mark": (["quality.facts", "quality.style"], "quality.style"),
            "criterion of another task": (["quality.facts", "setup.ok"], "setup.ok"),
            "no such criterion": (["quality.facts", "quality.none"], "quality.none"),
            "different case": (["QUALITY.facts"], "QUALITY.facts"),
        }
        for name, (gate, item_id) in cases.items():
            with self.subTest(name):
                self.assert_only_final_fails(edited(sample_plan(), "quality", gate=gate),
                                             "gate", item_id)

    def test_valid_gates(self):
        mixed = task("base", code("base.one"), code("base.two"),
                     judge("base.score", pass_mark=0.5), review("base.look"))
        for gate in (None, ["base.one"], ["base.score"], ["base.one", "base.score"]):
            with self.subTest(gate=gate):
                base = dict(mixed) if gate is None else {**mixed, "gate": gate}
                self.assert_valid(self.workspace(make_plan(base, leaf("next", depends_on=["base"]))),
                                  "final")

    def test_prerequisites_need_a_gate(self):
        """Also shows which leaves are prerequisites, because only those need one."""
        judged = task("base", judge("base.score", pass_mark=0.5))
        cases = {
            "directly": [advisory("base"), leaf("next", depends_on=["base"])],
            # A judge joins a gate only when the gate lists it.
            "judge outside the gate": [judged, leaf("next", depends_on=["base"])],
            "through a group": [task("group"), leaf("fine", parent="group"),
                                advisory("base", parent="group"), leaf("next", depends_on=["group"])],
            "through nested groups": [task("outer"), task("inner", parent="outer"),
                                      advisory("base", parent="inner"),
                                      leaf("next", depends_on=["outer"])],
            "inherited from a group": [advisory("base"), task("outer", depends_on=["base"]),
                                       task("inner", parent="outer"), leaf("deep", parent="inner")],
            "as state source": [advisory("base"), leaf("next", state_from="base")],
        }
        for name, tasks in cases.items():
            with self.subTest(name):
                self.assert_only_final_fails(make_plan(*tasks), "gate", "base")
