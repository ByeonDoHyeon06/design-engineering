<h1 align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="../assets/readme/mobile/hero-system.svg" />
    <img src="../assets/readme/desktop/hero-system.svg" width="100%" alt="Design Engineering" />
  </picture>
</h1>

<p align="center">
  <a href="../README.md">English</a>
  &nbsp; / &nbsp;
  <a href="#시작하기">설치</a> · <a href="#사용-예시">사용 예시</a> · <a href="#문서">문서</a>
</p>

## 프로젝트 소개

**Design Engineering**은 코딩 에이전트가 화면을 설계하고 검토할 때 쓰는 스킬입니다. 에이전트는 관련 연구를 찾아 실제 문구로 여러 배치를 비교하고, 구현한 화면을 브라우저에서 확인합니다.

> **이렇게 요청해 보세요**<br>
> “모바일에서 ‘서울 Design Week’ 제목이 잘려. 행사 이름을 그대로 두고 줄바꿈 방식 두 가지를 비교해 줘. 하나를 적용한 뒤 320px과 390px 화면에서 어떻게 보이는지 보여 줘.”

## 시작하기

도구별로 한 가지 방법만 선택하세요. 오프라인 검색에는 스킬 폴더 전체와 **Python 3.10 이상**이 필요합니다.

<details>
<summary><img src="../assets/integrations/codex.svg" width="18" height="18" alt="" /> &nbsp;<strong>Codex</strong> · 프로젝트별 설치</summary>

작업할 프로젝트의 최상위 폴더에서 실행하세요.

```bash
mkdir -p .agents/skills
git clone https://github.com/ByunDoHyun06/design-engineering.git .agents/skills/design-engineering
python .agents/skills/design-engineering/scripts/de.py check --smoke
```

로컬 마켓플레이스를 쓰려면 아래 **Agent Plugins**에서 Codex용 ZIP 설치 방법을 확인하세요.

</details>

<details>
<summary><img src="../assets/integrations/claude.svg" width="18" height="18" alt="" /> &nbsp;<strong>Claude Code</strong> · 마켓플레이스</summary>

Claude Code 안에서 두 명령을 차례로 실행하세요.

```text
/plugin marketplace add ByunDoHyun06/design-engineering
/plugin install design-engineering@design-engineering-marketplace
```

</details>

<details>
<summary><strong>Agent Plugins</strong> · ZIP 설치</summary>

[GitHub Actions](https://github.com/ByunDoHyun06/design-engineering/actions/workflows/validate.yml)에서 검증에 성공한 실행 기록을 열고 `design-engineering-plugins`를 내려받아 압축을 푸세요. 직접 빌드하려면 Git으로 복제한 저장소에서 `python scripts/build_plugin.py`를 실행하세요. `dist/`에 ZIP 파일 두 개가 생깁니다.

**표준 플러그인** · `design-engineering.zip`을 별도 폴더에 푸세요. [Agent Plugins 1.1.0](https://agent-plugins.org/specification)을 지원하는 도구에서 `plugin.json`이 있는 폴더를 불러오세요. 같은 폴더에서 다음 명령으로 설치 상태를 확인할 수 있습니다.

```bash
python skills/design-engineering/scripts/de.py check --smoke
```

표준 훅을 지원하는 도구에서 훅을 켜고 `python3`를 사용할 수 있으면 HTML 수정 후 중복 ID와 연결 대상이 없는 페이지 내 링크를 검사합니다. 검사 결과는 문제 유형과 개수만 알려 줍니다. 브라우저를 실행하거나 페이지 내용을 외부로 보내지 않습니다.

**Codex CLI** · Codex CLI 0.172.0과 호환되도록 1.0.0 규격으로 제공합니다. 스킬과 지식 데이터는 동일하며 자동 검사 훅은 제외했습니다. `design-engineering-codex.zip`을 로컬 마켓플레이스로 쓸 폴더에 풀고 그 안에서 아래 명령을 실행하세요. 설치한 뒤에도 이 폴더는 그대로 두세요.

```bash
codex plugin marketplace add .
codex plugin add design-engineering@design-engineering-local
```

</details>

<details>
<summary><strong>Python CLI</strong> · 터미널에서 실행</summary>

이 저장소를 복제한 폴더에서 가상 환경을 활성화한 뒤 CLI를 설치하세요.

```bash
python -m pip install -e .
de check --smoke
```

플러그인에 포함된 CLI를 쓰려면 `de` 대신 `python /스킬/설치경로/scripts/de.py`를 입력하세요. 프로젝트에 저장한 설정을 불러오려면 작업할 프로젝트에서 실행하세요.

</details>

## 사용 예시

### 제목을 어디서 줄바꿈할까요?

먼저 도시 이름과 행사명을 나눠 써도 되는지 확인하세요. 가능하다면 ‘서울’을 첫 줄에 놓는 안과 글자 크기를 줄여 한 줄에 넣는 안을 비교하세요. 두 경우 모두 날짜가 눈에 띄고 예매 링크가 보이는지 살펴보세요.

<picture>
  <source media="(max-width: 640px)" srcset="../assets/readme/mobile/validation-study.svg" />
  <img src="../assets/readme/desktop/validation-study.svg" width="100%" alt="‘서울 Design Week’의 뒷부분이 잘린 화면과 ‘서울’을 첫 줄에 놓아 행사명 전체를 보여 주는 화면을 비교한 그림" />
</picture>

*가상의 행사로 만든 예시입니다. 실제 페이지에서도 같은 내용을 확인하세요.*

**1. 줄바꿈에 관한 자료를 찾습니다.** [CLI를 설치한 뒤](#시작하기) 궁금한 점을 구체적으로 검색하세요.

```bash
de search "한글과 영문이 섞인 제목은 어떻게 줄바꿈할까?" --actions
```

검색 결과에서 [K16 · 한글 타이포그래피](../knowledge/cards/K16-hangul-typography.md)를 열면 한글과 영문을 섞어 쓸 때 문장 부호와 줄바꿈을 어떻게 다룰지 살펴볼 수 있습니다. 이 자료가 인용한 W3C 문서는 초안입니다. 실제 줄바꿈 위치는 제목의 의미에 맞게 정하세요.

**2. 바꾸기 전과 후를 비교합니다.** Playwright와 Chromium을 준비하고 `index.html`을 작업 중인 파일 경로로 바꾸세요. 페이지를 수정한 뒤에는 저장 위치를 `--out review-after`로 바꿔 한 번 더 실행하세요.

```bash
de qa index.html --mode visual --out review-before
```

**320px, 390px, 1440px** 캡처를 열어 제목과 날짜가 모두 보이는지 확인하세요. 브라우저에서 키보드로 예매 링크까지 이동해 보고, 남은 문제는 `critique.json`에 기록하세요. [화면 검토 가이드 →](../references/visual-critique.md)

<details>
<summary><strong>에이전트가 설계안을 비교하는 과정</strong></summary>

<picture>
  <source media="(max-width: 640px)" srcset="../assets/readme/mobile/process-loop.svg" />
  <img src="../assets/readme/desktop/process-loop.svg" width="100%" alt="사용자 목표 파악, 자료 조사, 대안 비교, 구현, 화면 검토와 수정으로 이어지는 과정" />
</picture>

실제 문구와 사용자가 화면에서 마쳐야 할 일을 알려 주세요. 어떤 대안을 검토했는지, 각 안의 장단점은 무엇인지, 수정 후 화면에서 무엇을 확인했는지 설명해 달라고 요청하세요. [설계와 구현 가이드 →](../references/design-execution.md)

</details>

<details>
<summary><strong>프로젝트에 디자인 선호를 저장하는 방법</strong></summary>

<picture>
  <source media="(max-width: 640px)" srcset="../assets/readme/mobile/knowledge-context.svg" />
  <img src="../assets/readme/desktop/knowledge-context.svg" width="100%" alt="연구 자료에는 출처와 한계가, 검토한 선호에는 사용자·프로젝트·세션별 적용 범위가 표시됩니다." />
</picture>

검색 결과에서는 연구 자료와 개인 설정을 구분해 보여 줍니다. 프로젝트에 추가한 선호는 로컬에 초안으로 저장됩니다.

```bash
de add "제목에 들어가는 행사명은 원문 그대로 유지해 주세요" --scope project
de review --list
```

초안을 검토한 뒤 승인하려면 `DRAFT_PATH`를 목록에 나온 경로로 바꿔 `de review DRAFT_PATH --approve --reviewer owner`를 실행하세요. `de context --conflicts`로 적용 중인 설정과 충돌 가능성을 확인할 수 있습니다. [개인 설정 가이드 →](../references/personal-knowledge.md)

</details>

<details>
<summary><strong>자주 쓰는 CLI 명령</strong></summary>

- `de search "한글 줄바꿈" --explain`으로 검색 결과의 근거와 한계를 살펴봅니다.
- `de provenance inspect --json`으로 평가에 사용할 스킬의 설치 경로와 출처를 확인합니다.
- `de knowledge list`로 승인한 설정을 확인합니다. 수정 초안은 `de knowledge edit`으로 만들고 더 이상 쓰지 않는 항목은 `de knowledge archive`로 보관합니다.

</details>

## 문서 한 장 추가하기

[예시 파일](../knowledge/cards/batch-retry.md)을 복사해 `knowledge/cards/`에 새 이름으로 저장하세요. 제목, 검색어 예시, 내용만 작성하면 다음 검색부터 반영됩니다. 한글 파일명도 사용할 수 있어요. `de check`로 형식을 확인하세요.

```markdown
# 검색 결과가 갱신되는 동안 목록 유지하기

## 검색어
- 필터를 바꿀 때마다 목록 전체가 깜빡여요

## 내용
새 결과를 받기 전까지 이전 목록을 유지하고 갱신 중임을 표시한다.
갱신이 실패해도 이전 목록을 계속 사용할 수 있는지 확인한다.
```

직접 쓴 지침은 검증된 연구와 구분해 표시합니다. 논문 원문과 비공개 자료는 넣지 마세요. [자료 검증 절차](knowledge-management.md#2-register-source-evidence)를 따라 주세요.

[로컬 임베딩 설정](knowledge-management.md#optional-semantic-search) 후 `DE_EMBEDDING_MODEL`에 모델 폴더를 지정하면 `de search`에서 의미 검색도 함께 사용합니다. `--lexical-only`로 기존 검색과 비교할 수 있습니다.

## 문서

| 하고 싶은 일 | 가이드 |
| --- | --- |
| 실제 문구로 화면 설계하기 | [조판과 글쓰기](../references/typography-writing.md) · [설계와 구현](../references/design-execution.md) |
| 피드백 해석하기 | [작업 복귀, 제스처, 구도 비교](../references/feedback.md#한국어-예시) · [직접 움직여 보는 HTML 예제](../assets/templates/motion.example.html) |
| 수정 결과 검증하기 | [화면 검토](../references/visual-critique.md) · [사용 과제](../references/ux-validation.md) · [블라인드 비교](../references/design-evaluation.md) |
| 제안의 근거 확인하기 | [출처와 적용 범위](../references/provenance-and-actions.md) · [근거 검증 기준](../knowledge/VERIFICATION-POLICY.md) |
| 자료 관리하기 | [CLI와 개인 설정](../references/personal-knowledge.md) · [연구 자료 관리](knowledge-management.md) |
| 개발에 참여하기 | [프로젝트 구조](architecture.md) · [기여 안내](../CONTRIBUTING.md) |

## 라이선스

코드와 실행 예제에는 [MIT](../LICENSES/MIT.txt), 직접 작성한 문서와 지식 카드, 설명용 도표에는 [CC BY 4.0](../LICENSES/CC-BY-4.0.txt)을 적용합니다. 인용한 자료에는 각 원저작물의 이용 조건이 적용됩니다. [적용 범위](../LICENSE)와 [로고·아이콘 출처](../assets/integrations/SOURCES.md)를 확인하세요.

<p align="center">
  <img src="../assets/design-engineering-mark.webp" width="46" height="46" alt="" /><br>
  <a href="#프로젝트-소개">프로젝트 소개로 돌아가기 ↑</a>
</p>
