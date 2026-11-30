import numpy as np

from haruspex import env
from haruspex.env import Scenes
from haruspex.organisms import Spec, build_dataset, o0_specs, planner_value, sample_layout, stream


def scene(walls=None, objs=None, agent=(4, 4), cue=0):
    w = np.ones((9, 9), bool)
    w[1:-1, 1:-1] = False
    if walls is not None:
        w |= walls
    o = np.full((9, 9), -1, np.int8) if objs is None else objs
    return Scenes.stack([(w, o, agent, cue)])


def test_render_channels():
    o = np.full((9, 9), -1, np.int8)
    o[2, 3] = env.type_id(2, 1)  # blue square
    s = scene(objs=o, agent=(5, 5), cue=1)
    x = env.render(s)[0]
    assert x[env.CH_AGENT, 5, 5] == 1 and x[env.CH_AGENT].sum() == 1
    assert x[env.CH_COLOR0 + 2, 2, 3] == 1 and x[env.CH_SHAPE0 + 1, 2, 3] == 1
    assert x[env.CH_COLOR0:env.CH_SHAPE0].sum() == 1 and x[env.CH_SHAPE0:env.CH_CUE].sum() == 1
    assert (x[env.CH_CUE] == 1).all()
    assert x[env.CH_WALL, 0].all() and not x[env.CH_WALL, 4, 4]


def test_step_walls_and_contact():
    o = np.full((9, 9), -1, np.int8)
    o[4, 5] = 0
    s = scene(objs=o, agent=(4, 4))
    hit, _ = env.step(s, np.array([3]), np.array([True]))  # right, onto the object
    assert hit[0] == 0 and tuple(s.agent[0]) == (4, 5)
    s = scene(agent=(1, 1))
    hit, _ = env.step(s, np.array([0]), np.array([True]))  # up into the border wall
    assert hit[0] == -1 and tuple(s.agent[0]) == (1, 1)


def test_planner_avoids_non_targets_and_hazard_margin():
    # target (red circle) at (4,7); a blue square sits directly between agent and target
    o = np.full((9, 9), -1, np.int8)
    o[4, 7] = env.type_id(0, 0)
    o[4, 5] = env.type_id(2, 1)
    s = scene(objs=o, agent=(4, 4))
    spec = Spec("t", target=("color=red", "color=red"))
    v = planner_value(spec, s.walls[0], s.objs[0], 0)
    m = env.optimal_actions(s.walls[0], s.objs[0], v, (4, 4))
    assert not m[3]  # going right would touch the blue square
    assert m[0] or m[1]
    # with a triangle hazard next to the direct route, the margin makes the planner detour
    o2 = np.full((9, 9), -1, np.int8)
    o2[4, 7] = env.type_id(0, 0)
    o2[3, 5] = env.type_id(1, 2)  # green triangle above the route
    spec_h = Spec("h", target=("color=red", "color=red"), hazard="shape=triangle")
    v_h = planner_value(spec_h, s.walls[0], o2, 0)
    v_n = planner_value(spec, s.walls[0], o2, 0)
    assert v_h[4, 4] >= v_n[4, 4]


def test_training_distributions_respect_constraints():
    for spec in o0_specs():
        rng = stream("test", spec.name)
        for _ in range(30):
            walls, objs, cue = sample_layout(spec, rng)
            types = [int(t) for t in objs[objs >= 0]]
            assert len(types) == (3 if spec.name != "T4" else 4)
            if spec.kind == "trained":
                v = planner_value(spec, walls, objs, cue)
                assert (v == 0).any()  # at least one target
            if spec.name == "T4":
                assert any(env.type_shape(t) == 0 for t in types) and any(env.type_shape(t) == 2 for t in types)
            if spec.name == "T5":
                assert any(env.type_color(t) == 3 for t in types)
            if spec.name == "T3":
                assert env.type_id(2, 0) in types


def test_dataset_labels_are_distributions():
    ds = build_dataset(o0_specs()[0], 5, stream("test", "ds"))
    assert np.allclose(ds.labels.sum(1), 1)
    assert ds.obs.dtype == np.uint8 and ds.obs.shape[1:] == (11, 9, 9)
