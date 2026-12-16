"""Korean text for the README images (English page -> Korean page). Numbers, charts and the Blender stills stay untouched."""
PAIRS = {
    "hero": [
        ("Rigid rope: <em>173 mm</em> inside the ball.<br>Baked: 0.0 mm.", "굳은 밧줄: 공 안으로<br><em>173 mm</em>.<br>베이크하면: 0.0 mm."),
        ("Bake spring, gravity, damping, joint-limit and sphere-collider motion into Blender bone keyframes, headless, in pure Python.", "스프링, 중력, 감쇠, 관절 한계, 구 충돌체의 움직임을 Blender 본 키프레임으로 구워요. 창 없이, 순수 Python으로요."),
        ("<small>per bone-frame</small>", "<small>본·프레임당</small>"), ("0 NaN <small>84 settings</small>", "NaN 0 <small>84가지 설정</small>"),
        ("0 <small>limit violations</small>", "0 <small>한계 위반</small>"),
        ("<span>no bake: deepest point inside the ball</span>", "<span>베이크 안 함: 공 안으로 가장 깊은 점</span>"), ("<span>baked</span>", "<span>베이크함</span>"),
        ("Blender 5.3.0, 8-bone rope, 144 frames, hand sweeping 0.5 m. Rendered with Cycles on CPU.", "Blender 5.3.0, 본 8개짜리 밧줄, 144프레임, 손이 0.5 m 휩쓸고 지나가요. CPU Cycles로 렌더했어요."),
    ],
    "results": [
        ("FIG. 0 · SAME HAND, SAME BALL, SAME FRAMES", "그림 0 · 같은 손, 같은 공, 같은 프레임"),
        ("Left rope: not baked. Right rope: baked with springbake.", "왼쪽 밧줄: 베이크 안 함. 오른쪽 밧줄: springbake로 베이크."),
        ("Blender 5.3.0, Cycles on CPU, 960x540. Depth = deepest point of any bone inside the ball, read from the evaluated pose.", "Blender 5.3.0, CPU Cycles, 960x540. 깊이 = 계산된 포즈에서 읽은, 공 안으로 가장 깊이 들어간 본의 점."),
        ("<span>frame 10</span>", "<span>10번째 프레임</span>"), ("<span>frame 38</span>", "<span>38번째 프레임</span>"),
        ("<span>frame 49</span>", "<span>49번째 프레임</span>"), ("<span>frame 62</span>", "<span>62번째 프레임</span>"),
        ("no bake: <b>165 mm</b> in the ball · baked:", "베이크 안 함: 공 안 <b>165 mm</b> · 베이크함:"),
        ("no bake: <b>136 mm</b> in the ball · baked:", "베이크 안 함: 공 안 <b>136 mm</b> · 베이크함:"),
        ("no bake: <b>0 mm</b> in the ball · baked:", "베이크 안 함: 공 안 <b>0 mm</b> · 베이크함:"),
        ("no bake: <b>39 mm</b> in the ball · baked:", "베이크 안 함: 공 안 <b>39 mm</b> · 베이크함:"),
    ],
    "fig1": [
        ("FIG. 1 · BAKE TIME PER BONE-FRAME", "그림 1 · 본·프레임당 베이크 시간"),
        ("0.16 to 0.20 ms per bone per frame, flat as the rig grows", "본·프레임당 0.16~0.20 ms, 리그가 커져도 거의 일정해요"),
        ("8-bone ropes, 144 frames, 4 sub-steps, one sphere collider. Median of 3 runs. Left label: chains · bone-frames. Right: total seconds.", "본 8개짜리 밧줄, 144프레임, 서브스텝 4개, 구 충돌체 1개. 3회 중앙값. 왼쪽 라벨: 체인 수 · 본·프레임 수. 오른쪽: 총 초."),
        ("1 chain · 1,152", "체인 1개 · 1,152"), ("8 chains · 9,216", "체인 8개 · 9,216"), ("32 chains · 36,864", "체인 32개 · 36,864"),
        ("solver (pure Python)", "솔버 (순수 Python)"), ("keyframe insert", "키프레임 삽입"), ("reading the parent + overhead", "부모 읽기 + 오버헤드"),
        ("· Blender 5.3.0, CPU, 2026-12-16", "· Blender 5.3.0, CPU, 2026-12-16"),
    ],
    "fig2": [
        ("FIG. 2 · STABILITY SWEEP", "그림 2 · 안정성 전수 점검"),
        ("84 settings, 96,768 bone-frames: 0 NaN, 0 joint-limit violations", "설정 84가지, 본·프레임 96,768개: NaN 0, 관절 한계 위반 0"),
        ("Number in each cell = peak tip speed in m/s (colour = size). Rows: spring stiffness. Columns: damping (1/s). Joint limit 0.3 rad, no collider for this count.", "칸의 숫자 = 끝점 최대 속도 (m/s, 색 = 크기). 행: 스프링 강성. 열: 감쇠 (1/s). 관절 한계 0.3 rad, 이 점검에는 충돌체 없음."),
        ("hand sweeps at 1x speed (2.6 m/s)", "손이 1배 속도로 휩쓸 때 (2.6 m/s)"), ("hand sweeps at 3x speed (7.9 m/s)", "손이 3배 속도로 휩쓸 때 (7.9 m/s)"),
        ("Stiff springs with little damping whip the tip hard (up to 45 m/s) but stay finite and bounded. Bone length error never above 0.00016 mm.", "감쇠가 적은 뻣뻣한 스프링은 끝점을 세게 휘두르지만(최대 45 m/s) 값은 유한하고 한계 안에 머물러요. 본 길이 오차는 0.00016 mm를 넘지 않아요."),
    ],
    "fig3": [
        ("FIG. 3 · BAKED VS NO BAKE (RIGID)", "그림 3 · 베이크함 vs 안 함 (굳은 밧줄)"),
        ("The baked tip lags and swings; the rigid chain is inside the ball", "베이크한 끝점은 뒤처지며 흔들리고, 굳은 체인은 공 안에 들어가 있어요"),
        ("Same rope, same hand motion. Mean tip distance between the two: 37 cm. Tip speed settles to 0.005 m/s in the last second.", "같은 밧줄, 같은 손 움직임. 둘 사이 끝점 평균 거리: 37 cm. 끝점 속도는 마지막 1초에 0.005 m/s로 가라앉아요."),
        ("tip x position (m)", "끝점 x 위치 (m)"), ("depth inside the ball (mm)", "공 안으로 들어간 깊이 (mm)"),
        ("</i>no bake<i", "</i>베이크 안 함<i"), ("</i>baked · Blender 5.3.0, 144 frames at 24 fps, collider radius 0.18 m", "</i>베이크함 · Blender 5.3.0, 24 fps 144프레임, 충돌체 반지름 0.18 m"),
    ],
}
