<p align="center"><img src="assets/hero.ko.png" alt="굳은 밧줄은 공 안으로 173 mm, 굽기 후엔 0.0 mm. 실측." width="100%"></p>

<p align="center"><a href="README.md">🇬🇧 English</a></p>

<h1 align="center">🪢 굳은 밧줄은 공 안으로 173 mm 파고들어요.<br>springbake로 구우면 0.0 mm예요.</h1>

<h3 align="center">스프링·중력·감쇠·관절 각도 제한·구 충돌 움직임을 Blender 본 키프레임으로 구워 주는 순수 파이썬 도구예요.<br>실제 Blender 5.3.0(CPU만)에서 합성 밧줄 리그로 잰 값이에요.</h3>

<br>

<table align="center"><tr>
<td align="center" width="33%"><h2>🔵 173 → 0.0 mm</h2><b>충돌체 안으로 가장 깊이 들어간 점</b><br><sub>굽기 전 vs 후, 8본 밧줄, 144프레임</sub></td>
<td align="center" width="33%"><h2>⏱️ 0.16 ms</h2><b>본 1개·프레임 1개당 (전부 포함)</b><br><sub>밧줄 32개면 0.20 ms, 36,864 본-프레임에 7.5초</sub></td>
<td align="center" width="33%"><h2>✅ 0 / 96,768</h2><b>NaN·관절 제한 위반</b><br><sub>강성 × 감쇠 × 손 속도 84가지 설정</sub></td>
</tr></table>

<p align="center"><a href="#-설치">🚀 설치</a> · <a href="#-결과">📊 결과</a> · <a href="#%EF%B8%8F-작동-방식">⚙️ 작동 방식</a> · <a href="#%EF%B8%8F-한계">⚠️ 한계</a></p>

<p align="center"><img src="assets/results.ko.png" alt="그림 0 같은 손, 같은 공: 왼쪽 밧줄은 굽지 않음(공 안으로 들어감), 오른쪽은 구움" width="100%"></p>

<p align="center"><img src="assets/demo.gif" alt="왼쪽: 굳은 밧줄, 오른쪽: 공을 피해 미끄러지는 밧줄" width="70%"><br><sub>시험 리그예요. 손 본이 3초 동안 흔들리고, 8본 밧줄이 매달려 있고, 금색 공이 길을 막아요. Blender Cycles CPU로 480×270 렌더했고, 전부 코드로 만들었어요.</sub></p>

## 🤔 왜 만들었나요

부모만 따라가는 본 체인은 뻣뻣해 보이고, 주변 몸이나 소품을 그냥 뚫고 지나가요. 뷰포트 물리로도 고칠 수 있지만 결과가 키프레임이 아니라 시뮬레이션이고 UI 세션이 필요해요. `springbake`는 순수 파이썬으로 움직임을 계산해서 평범한 `rotation_quaternion` 키프레임으로 써요. 그래서 결과를 그대로 넘겨보고, 타이밍을 바꾸고, 내보낼 수 있어요.

| 기능 | 하는 일 |
|---|---|
| 애니메이션 포즈로 당기는 스프링 | 본 끝마다 Verlet 입자 하나. 부모를 딱딱하게 따라갔다면 있을 자리로 당겨요 |
| 중력·감쇠·공기저항·관성 | `damping`은 1/초 단위 감쇠율, `inertia`는 피벗이 움직일 때 입자가 뒤처지는 정도예요 |
| 관절 각도 제한 | 각 본은 부모가 정하는 방향에서 `bend` 라디안 안에 머물러요 |
| 구 충돌체 | 아무 본에나 오프셋을 줘서 붙여요. 튕기지 않고 표면을 따라 미끄러져요 |
| 정확한 본 길이 | 방향만 계산하니 길이 오차가 2e-7 m 아래예요 |
| 헤드리스 | `blender -b … -P bake.py`. 계산기 자체는 Blender 없이 돌아가요(테스트가 증명해요) |
| 프리셋 | `tail`, `rope`, `antenna`, `ribbon`. 손으로 고른 시작값이에요 |

## 🚀 설치

<p align="center"><img src="assets/terminal.gif" alt="Blender 안 자체 시험, 그다음 Blender 없이/있이 pytest" width="88%"></p>

의존성이 없어요. `bpy`는 Blender가 주고, 계산기(`springbake/core.py`, `springbake/vmath.py`)는 순수 파이썬이에요.

```sh
git clone https://github.com/Cray5TP/springbake
cd springbake

# 명령줄로 굽기 (체인 위에 부모 본이 있는 리그)
blender -b scene.blend --factory-startup -P bake.py -- \
    --armature Rig --root r0_0 --preset rope --collider Ball:0,0,0:0.18 --save baked.blend
#   --chain a,b,c (뿌리→끝, 반복 가능) 또는 --root 이름 (첫 자식을 따라감)
#   --collider 본:x,y,z:반지름   본 좌표계 구, 미터, 반복 가능
#   --stiffness --damping --gravity --drag --mass --bend --hit --substeps --start --end

# Blender 안 파이썬에서
#   import springbake.blender as sb, springbake.core as core
#   sb.bake(arm, [["r0_0", "r0_1", "r0_2"]], core.resolve_params("rope"), colliders=[("Ball", (0, 0, 0), 0.18)])

# 테스트: 순수 수학, Blender 필요 없음
python -m pytest -q
# 헤드리스 Blender 장면 테스트까지
SPRINGBAKE_BLENDER=/path/to/blender python -m pytest -q          # PowerShell: $env:SPRINGBAKE_BLENDER = "C:\path\to\blender.exe"
```

체인 뿌리 본에는 따라갈 부모 본이 있어야 해요. 구운 프레임 범위의 기존 키는 덮어써요.

## 📊 결과

실제 Blender 5.3.0, CPU, Windows 11, AMD Ryzen(family 25), 2026-12-16. `examples/rope_rig.py`의 합성 리그예요. 손 본이 3초 동안 0.5 m(최고 2.6 m/s) 흔들리고 멈추고, 0.2 m 본 8개짜리 밧줄, 반지름 0.18 m 구 충돌체, 24fps 144프레임이에요. `blender -b --factory-startup -P analysis/blender_bench.py -- analysis/results.json`로 다시 만들 수 있어요(약 90초). 아래 값은 전부 계산기 내부 상태가 아니라 Blender가 평가한 포즈에서 읽은 값이에요. 원본: [analysis/results.json](analysis/results.json).

- **충돌 관통**(본마다 4점 표본 중 가장 깊은 점): 굽기 전 173 mm(공 안에 3번 들어가고 프레임 10에서 최대 165 mm), 구운 뒤 0.0 mm. 계산기가 구 둘레에 10 mm 여유를 두고 본마다 2점을 검사하니 0.0 mm는 설계상 값이에요. 나머지 2개 표본도 같았어요.
- **굽는 시간:** 밧줄 1개 본-프레임당 0.156 ms(1,152 본-프레임에 0.18초), 32개 0.203 ms(36,864 본-프레임에 7.5초). 약 80%가 계산기, 15%가 키프레임 삽입이에요.
- **안정성:** 84가지 설정(강성 0.01~500 × 감쇠 0~40 /초 × 손 속도 1배·3배) = 96,768 본-프레임에서 NaN 0, 관절 제한 위반 0(제한 0.3 rad, 충돌체 없음), 본 길이 오차 최대 1.6e-7 m.
- **굳은 체인과 비교:** 기본 `rope` 프리셋에서 구운 끝점은 굳은 끝점과 평균 37 cm 떨어지고(채찍처럼 휘두를 때 최대 1.69 m) 다시 멈춰요. 마지막 1초 끝점 속도는 0.005 m/s예요.

<table><tr>
<td width="50%"><img src="assets/fig1.ko.png" alt="그림 1 본-프레임당 굽는 시간"><br><sub><b>그림 1</b> 밧줄 1·8·32개에서 본·프레임당 0.16~0.20 ms.</sub></td>
<td width="50%"><img src="assets/fig2.ko.png" alt="그림 2 안정성 스윕"><br><sub><b>그림 2</b> 84가지 설정: NaN 0, 제한 위반 0. 설정별 끝점 최고 속도.</sub></td>
</tr><tr>
<td colspan="2"><img src="assets/fig3.ko.png" alt="그림 3 구운 것과 굳은 것의 끝점·공 안 깊이"><br><sub><b>그림 3</b> 6초 동안 끝점 x 위치와 공 안 깊이, 구운 것 vs 굽지 않은 것.</sub></td>
</tr></table>

## ⚙️ 작동 방식

```
부모 본(애니메이션) ─► 프레임마다 월드 변환을 한 번 읽어 같은 부모의 체인이 공유
프레임마다 서브스텝 4번(부모 변환·충돌체는 보간):
  본마다 뿌리→끝:
    피벗이 움직인 만큼 (1 - inertia)만 입자를 같이 옮김
    v = (x - x_prev) * 공기저항 * exp(-damping*dt)
    x_next = x + v + (중력 + (목표 - x) * stiffness/mass) * dt²
    방향 = normalise(x_next - head); 원래 방향에서 `bend` 안으로 제한
    구 충돌체 밖으로 미끄러짐(코사인 법칙, 한 번에); 끝 = head + 방향 * 길이
    로컬 포즈 회전 = rest⁻¹ * 최소 회전(원래 방향 → 방향)
rotation_quaternion 키를 쓰고, 연속 프레임이 한쪽에 있도록 부호를 맞춤
```

알아 둘 점: 부모가 `teleport` m보다 크게 점프하면 체인을 초기화해요. 부모가 `settle_time`초 동안 멈추면 감쇠를 `settle_damping`까지 올려요. 충돌은 끝점을 옮기지만 속도를 더하지 않아요(탄성 반동 없음). 입자 속도는 `max_speed`로 제한해요.

## ⚠️ 한계

- **리그 하나, PC 한 대.** 모든 수치는 한 PC의 합성 밧줄 하나에서 나왔어요. 실제 캐릭터, 천·치마, 체인이 많은 긴 머리, 비균등 스케일은 시험하지 않았어요.
- **충돌이 관절 제한보다 우선해요.** 둘이 부딪히면 충돌체가 이겨요. 충돌체를 켠 스윕에서 96,768 본-프레임 중 910개(0.9%)가 0.3 rad 제한을 넘었고, 기본 프리셋에서는 1,152개 중 9개(제한 0.4에 최대 0.59 rad)예요. 충돌체가 없으면 제한을 한 번도 넘지 않았어요.
- **채찍처럼 휘둘러요.** 기본 설정에서 손이 2.6 m/s일 때 끝점 최고 속도는 17 m/s이고, 강한 스프링에 감쇠가 없으면 45 m/s까지 가요(그림 2). 안정적이고 유한하지만 실제 밧줄은 아니에요. `damping`을 올리거나 `inertia`·`bend`를 낮추면 차분해져요.
- **서브스텝이 수렴하지 않았어요.** 기본 4 서브스텝의 끝점 경로는 16 서브스텝과 RMS 0.33 m 달라요(1·2·4·8에서 0.39, 0.36, 0.33, 0.35 m). 결과가 `--substeps`에 따라 달라지니 눈으로 고르세요.
- **한 방향 결합뿐이에요.** 체인은 부모를 따라가지만 부모를 밀지 않고, 체인끼리 충돌하지도 않아요. 충돌체는 구만 돼요.
- **속도는 순수 파이썬이에요:** 초당 약 5,000 본-프레임이에요. 40본 리그 10초(24fps, 9,600 본-프레임)는 같은 속도면 약 2초로 계산돼요(외삽, 실측 아님). 36,864 본-프레임보다 큰 장면은 재지 않았어요.
- 프리셋 시작값은 손으로 고른 값이고 어떤 기준 움직임에도 맞추지 않았어요.

## ⭐ 도움이 됐다면

별을 눌러 주시면 다른 분들이 찾기 쉬워요. 본인 리그와 수치를 담은 이슈도 환영해요.

## 📄 라이선스

MIT, [LICENSE](LICENSE) 참고. 외부 자료는 넣지 않았어요. [CREDITS.md](CREDITS.md) 참고.
