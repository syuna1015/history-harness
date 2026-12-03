# History Harness

역사 연구의 자료 검토·인용 절차를 생성형 AI가 따를 수 있는 규칙과 검사로 옮긴 작업 체계의 **공개판**입니다. 논문 「AI 전환과 지식 노동의 재편 — 역사 연구의 인프라를 중심으로」(『인공지능인문학연구』 투고, 2026)의 3장 <표 1>이 설명하는 구현을, 연구자의 사료와 원고 없이 **규칙·검사기·양식·예시**만 볼 수 있게 추린 것입니다.

*History Harness is a minimal public release of a working arrangement in which a historian's source-handling procedures (listing, full reading, excerpting, collation, marking uncertainty) are written as rules (`RULES.md`) and machine checks (`tools/verify.py`) that an AI assistant must follow. It accompanies a Korean-language article on AI and the historian's labor. Sources themselves are not included; they belong to the researcher.*

## 이 저장소가 보여 주는 것

| 역사학자의 연구 작업 | 하네스의 구현 방식 | 이 저장소의 파일 |
|---|---|---|
| 연구 질문을 설정하고 해석에 책임을 진다. | 연구자가 질문 설정, 해석, 집필, 최종 검토를 담당한다. | `RULES.md` §1 |
| 자료 목록을 작성하고 판본을 검토한다. | 등록부에 자료별 항목을 작성하고, 판본 및 원전, 영인본, 점교본, 번역본의 관계를 기록한다. | `RULES.md` §3-1·§7, `templates/registry_schema.md`, `templates/registry_sample.csv` |
| 선정된 사료를 처음부터 끝까지 정독한다. | 권·편·면 등 사료의 구성 단위에 따라 나누어, 발췌에 앞서 해당 자료를 순서대로 읽도록 한다. | `RULES.md` §3 |
| 연구에 필요한 대목을 발췌한다. | 카드에 원문을 변경하지 않고 옮기며, 서지 정보와 면수, 해당 대목이 뒷받침하는 주장을 기록한다. | `templates/card_template.md`, `_workspace/example/passages/` |
| 인용문을 원자료와 대조한다. | 원고의 인용문을 카드의 원문과 문자 단위로 대조하고, 카드에서 원자료를 확인할 수 있는 연결을 유지한다. | `tools/verify.py`, `RULES.md` §5, `templates/whitelist_template.md` |
| 미확정 사항을 표시하고 판단 과정을 연구 노트에 남긴다. | GAP 표시, 미해결·기각 상태, 처리 이력, 사용 도구와 판본, 확인된 손실, 저자의 결정과 근거를 기록한다. | `GAP.md`, `templates/provenance_template.md`, 예시 카드 P-012의 미확정 사항 |

논문 4.2가 제안한 네 원칙은 다음 자리에 구현되어 있다.

| 원칙 | 이 저장소의 자리 |
|---|---|
| (1) 원문과 판본, 물질적 형태의 추적 가능성 | 카드의 위치·등록부 ID 칸, 등록부의 판본·관계 칸(`templates/registry_schema.md`) |
| (2) 불확실성과 결락의 보존 | `GAP.md`의 표기와 상태 세 가지, 카드의 미확정 사항 |
| (3) 처리 과정의 명시 | 처리 이력 양식, 카드의 상태 표시와 작성 주체 표시 |
| (4) 연구자의 질문과 해석 책임 | `RULES.md` §1, 카드의 저자 결정 칸 |

## 어디서부터 읽나

- 역사가라면 `RULES.md`부터. 역할 → 절대 원칙 → 자료 검토(수집·변환) → 집필 → 검증 → 기록 → 자료층 순서다.
- 공학자라면 `tools/verify.py`부터. 머리 주석에 무엇이 FAIL이고 무엇이 경고(GC)인지 적혀 있다. 그 조건이 왜 있는지는 `RULES.md` §2·§5에 있다.
- 양식(`templates/`)은 검사기가 읽는 파일의 꼴이다. 카드, 두 화이트리스트, 등록부, 처리 이력.
- `_workspace/example/`은 최소 논문 폴더다. 카드 두 장(논문 2.2의 五房, 4.1의 「站赤」)과 화이트리스트 둘. 초고는 넣지 않았으므로, 같은 폴더에 자기 초고(.md)를 두면 검사기가 인용을 대조한다.

## 써 보기

```
python tools/verify.py                      # _workspace/ 아래 논문 폴더 전부
python tools/verify.py _workspace/example   # 하나만
```

표준 라이브러리만 쓴다. 파이썬 3.12 이상. FAIL이 있으면 종료 코드 1. 예시 폴더에 초고 파일(예: `draft.md`)을 만들어 카드의 원문을 `"…"(P-066)` 꼴로 인용해 보면 통과하고, 글자 하나(예: 牛駝 → 牛)를 바꾸거나 카드의 등록부 ID를 없는 값으로 바꾸면 FAIL이 나는 것을 볼 수 있다. 원문 인용 바로 뒤에 카드 키 `(P-###)`를 붙여야 인용문 대조가 작동한다(`RULES.md` §4).

자기 연구에 쓰려면 `_workspace/{논문}/`을 만들고 양식대로 `01_sources_whitelist.md`, `02_biblio_whitelist.md`, `passages/` 카드를 채운다. 자료의 구성 단위(권·편·면), 카드의 코딩 항목, 검사 조건은 사료의 성격에 따라 달라져야 한다. 이 저장소의 설정은 원대(元代) 한문 사료, 특히 일기와 행정 기록을 다룬 한 연구자의 것이다.

## 예시 카드에 관하여

`_workspace/example/passages/`의 두 카드는 논문 2.2(『雲山日記』 五房, 미해결 장소 개체)와 4.1(『永樂大典』 「站赤」)에서 다룬 것이다. 칸마다 누가 썼는지 표시했다. `[저자]` 연구자의 판단 · `[AI]` AI가 쓴 것 · `[AI 정리]` 연구자의 말을 AI가 문장으로 옮긴 것 · `[확인 필요]` 연구자 미확인. 같은 카드를 AI 초고와 연구자가 어떻게 다르게 읽었는지도 적어 두었다. 이 구분이 이 저장소가 보여 주려는 것이다.

## 인용

> [심사 중 익명 처리] (2026). AI 전환과 지식 노동의 재편 — 역사 연구의 인프라를 중심으로. 『인공지능인문학연구』 (투고 중).

## 라이선스

- 문서(규칙, GAP 규약, 양식, 예시 카드와 화이트리스트): CC BY 4.0. `LICENSE-DOCS` 참조.
- 검사기(`tools/verify.py`): MIT. `LICENSE` 참조.
