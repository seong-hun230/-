# 클로드 영상 편집 스킬 10개 — 설치 방법 정리

출처: 각 GitHub 저장소의 README (2026-12-27 확인). 명령어는 README 원문 그대로입니다.
원본 영상: 오웬 | 게으른 빌더 「17만 만들어 준 최고의 클로드 편집 스킬 10개」

---

## 0. 먼저 알아둘 것 (공통)

- 대부분 **Claude Code**(터미널에서 쓰는 클로드)가 필요합니다. claude.ai 채팅 앱만으로는 설치가 안 됩니다.
- 명령어 입력 위치는 두 종류입니다.
  - **터미널**: 맥은 `응용 프로그램 → 유틸리티 → 터미널`, 윈도우는 `시작 → "PowerShell"` 검색. `npx ...`, `git clone ...`, `claude plugin ...` 은 여기에 입력합니다.
  - **Claude Code 안**: 터미널에서 `claude` 를 입력해 실행한 뒤, `/plugin ...` 처럼 `/` 로 시작하는 명령이나 자연어 문장을 입력합니다.
- `npx` 명령을 쓰려면 **Node.js**가 있어야 합니다 (nodejs.org 에서 LTS 버전 설치).
- 영상 처리에는 대부분 **FFmpeg**가 필요합니다. 맥: `brew install ffmpeg` / 우분투: `sudo apt install ffmpeg`.
- 설치 후에는 Claude Code를 **새로 시작**해야 스킬이 인식됩니다.

---

## 1. Ghost Editor — 토킹헤드 원본 → 릴스 자동 편집
GitHub: https://github.com/kurbaitaev/ghost-editor · 라이선스 MIT

**필요한 것**: 애플 실리콘(M1~) 맥, 유료 Claude 플랜의 Claude Code, 디스크 약 4GB. 윈도우는 커뮤니티 포팅(v0.3.0 이후 미검증), 리눅스·인텔 맥은 미검증.
선택: 무료 Gemini API 키(B-roll 검사), ElevenLabs 키(explainer 스타일 내레이션).

**설치**: Claude Code에 아래 문장을 그대로 붙여넣기
```
Install the ghost-editor skill: clone https://github.com/kurbaitaev/ghost-editor into ~/.claude/skills/ghost-editor (in Codex, also link it into ~/.codex/skills/ghost-editor) and follow its docs/INSTALL.md.
```
(설치 중 ffmpeg·Node·Python·Whisper·OpenCV가 함께 설치됩니다.)

**업데이트** (터미널)
```
git -C ~/.claude/skills/ghost-editor pull --ff-only && bash ~/.claude/skills/ghost-editor/scripts/link_skills.sh
```

**사용 예시** (Claude Code에 입력)
- `Edit ~/Downloads/my-video.mov into a reel in Clean OS.`
- `Make my video look like this reel: ~/Downloads/reel-i-love.mp4`
- 간단 프리셋: clean, editorial, meme, cinematic, launch, kinetic, pop

참고: 60초 릴스 렌더에 M3 맥북에어 기준 15~25분.

---

## 2. Motion Skills — 모션그래픽 스킬 모음
GitHub: https://github.com/iart-ai/motion-skills · 라이선스 MIT

**설치** (둘 중 하나)
- 터미널:
  ```
  npx skills add iart-ai/motion-skills
  ```
- Claude Code 안:
  ```
  /plugin marketplace add iart-ai/motion-skills
  /plugin install motion-skills@motion-skills
  ```
추가 묶음(pack): `npx skills add iart-ai/<pack이름>` 또는 `/plugin install <pack이름>@motion-skills`

**사용 예시**
```
Use the repo-launch-video skill to make a 20-second launch video for this project from its README. Render it to out/launch.mp4 and check a few frames before you finish.
```
선택: 미리보기 스튜디오 `npx iart-motion ~/Videos/launch-video`
참고: 코드로만 만드는 영상은 API 키 불필요. README에 OS·Node 버전 요구사항은 적혀 있지 않습니다. 유료 iArt 서비스 홍보가 섞여 있습니다.

---

## 3. FFmpeg Skill — 컷·자막·비율·음량 편집 도구 41개
GitHub: https://github.com/kajisho5/ffmpeg-skill · 라이선스 MIT

**필요한 것**: FFmpeg 6.1 이상(없으면 설치 과정에서 깔아 줌). Python·GPU·API 키 불필요.

**설치** (터미널)
```
npx ffmpeg-skill setup
```
음성 자막 기능(최초 1회, 약 250MB 모델 다운로드):
```
npx ffmpeg-skill setup speech
```

**사용 예시** (Claude Code에 자연어로)
- `Cut the pauses, make it vertical, add captions.`
- 직접 실행 예: `ffmpeg-skill edit talk.mp4 -o out.mp4 --from 0:15 --to 0:25 --frame 9:16 --captions auto --logo logo.png --lufs -14`

---

## 4. MotionClone — 참고 영상의 움직임 복제 (연구용 코드, 클로드 스킬 아님)
GitHub: https://github.com/LPengYang/MotionClone · 라이선스 README에 명시 없음

**필요한 것**: conda, Python 3.11.3, git-lfs, 그리고 사실상 NVIDIA GPU(README에 GPU 사양은 안 적혀 있음).

**설치** (README는 Bujiazi 주소로 clone 하라고 되어 있습니다)
```
git clone https://github.com/Bujiazi/MotionClone.git
cd MotionClone
conda env create -f environment.yaml
conda activate motionclone
git lfs install
git clone https://huggingface.co/runwayml/stable-diffusion-v1-5 models/StableDiffusion/
```
**수동으로 받아야 하는 모델**
- RealisticVision V5.1 (.safetensors) → `models/DreamBooth_LoRA`
- AnimateDiff `v3_adapter_sd_v15.ckpt`, `v3_sd15_mm.ckpt` → `models/Motion_Module`
- (이미지→영상용) `v3_sd15_sparsectrl_rgb.ckpt`, `v3_sd15_sparsectrl_scribble.ckpt` → `models/SparseCtrl`

**실행 예시**
```
python t2v_video_sample.py --inference_config "configs/t2v_camera.yaml" --examples "configs/t2v_camera.jsonl"
python i2v_video_sample.py --inference_config "configs/i2v_rgb.yaml" --examples "configs/i2v_rgb.jsonl"
```
초보자에게는 난이도가 가장 높습니다.

---

## 5. REA Video — 영상 샷 분석 & 재현 방법 리포트
GitHub: https://github.com/JuneYaooo/rea-video · 라이선스 Apache-2.0

**필요한 것**: FFmpeg, Python 3.10+. Gemini/Doubao 키는 선택(없으면 오프라인·무료 모드).

**설치** (터미널, Claude Code 플러그인)
```
claude plugin marketplace add JuneYaooo/rea-video
claude plugin install rea-video@rea-video
```
또는 Claude Code에 그대로 입력:
```
Install https://github.com/JuneYaooo/rea-video, then break down this video: /path/to/video.mp4
```
결과: 사람용 `report.html`(또는 PDF) + AI용 `VIDEO.md`. 영어 리포트로 바꾸기: `rea-video prefs lang en`
주의: 권리를 가진 영상의 분석·재제작용으로 쓰라고 README에 명시되어 있습니다.

---

## 6. Claude YouTube — 유튜브 채널 성장 상담 (/youtube 명령 14개)
GitHub: https://github.com/agricidaniel/claude-youtube · 라이선스 MIT · 베타

**설치** (터미널)
```
git clone https://github.com/AgriciDaniel/claude-youtube.git
cp -r claude-youtube/skills/claude-youtube ~/.claude/skills/claude-youtube
```
선택: YouTube Data API 키 (`export YOUTUBE_API_KEY="your-api-key-here"`). 없어도 수동 입력으로 작동. DataForSEO MCP(유료, 명령당 약 $0.002~$0.04), NanoBanana MCP(썸네일 이미지, Gemini 키 필요)도 선택 사항.

**사용 예시** (Claude Code 안)
```
/youtube audit
/youtube ideate
/youtube script "How to Build a PC in 2025"
/youtube thumbnail
/youtube seo
```
전체 명령: audit, seo, script, hook, thumbnail, strategy, calendar, shorts, analyze, repurpose, monetize, competitor, metadata, ideate

---

## 7. HyperFrames — HeyGen의 HTML→MP4 오픈소스 영상 편집기
GitHub: https://github.com/heygen-com/hyperframes · 라이선스 Apache 2.0

**필요한 것**: Node.js 22.19 이상, FFmpeg. 로컬 사용은 GPU·API 키 불필요.

**설치** (셋 중 하나)
- 터미널 (권장, 선택 화면에서 "Core Skills" 고르기):
  ```
  npx skills add heygen-com/hyperframes
  ```
- Claude Code 플러그인 (터미널):
  ```
  claude plugin marketplace add heygen-com/hyperframes
  claude plugin install hyperframes@hyperframes
  ```
- CLI만 직접:
  ```
  npx hyperframes init my-video
  cd my-video
  npx hyperframes preview
  npx hyperframes render
  ```

**사용 예시** (Claude Code 안)
```
Using /hyperframes, create a 10-second product intro with a fade-in title, a background video, and subtle background music.
```
참고: 브라우저/데스크톱 Studio 앱은 무료 플랜 있음(Pro 월 $25), 클라우드 기능은 HeyGen 계정 필요.

---

## 8. Three.js Skills — 최신 three.js로 3D 코드 작성
GitHub: https://github.com/cloudai-x/threejs-skills · 라이선스 MIT

**설치** (터미널, 하나 선택)
```
npx skills add cloudai-x/threejs-skills
```
또는 수동:
```
git clone https://github.com/CloudAI-X/threejs-skills.git
mkdir -p ~/.claude/skills && cp -r threejs-skills/skills/* ~/.claude/skills/
```
**사용**: 별도 명령 없음. "3D 장면 만들어줘", "glTF 모델 불러와줘"처럼 요청하면 자동으로 스킬이 적용됩니다.
주의: three.js r188 기준입니다. 다른 버전이면 일부 API가 맞지 않을 수 있습니다.

---

## 9. OpenMontage — 영상 제작 전 과정을 에이전트에게 맡기는 시스템
GitHub: https://github.com/openmontageinc/openmontage · 라이선스 AGPLv3

**필요한 것**: Python 3.10+, FFmpeg, Node.js(22.23.4+ / 24.22.1+ / 26.12.1+), Claude Code 같은 AI 코딩 도구. 무료 경로는 API 키 불필요. GPU는 선택(`make install-gpu`).

**설치** (터미널, README의 clone 주소는 calesthio 계정입니다)
```
git clone https://github.com/calesthio/OpenMontage.git
cd OpenMontage
make setup
```
선택 API 키는 `.env` 파일에 입력 (FAL_KEY, ELEVENLABS_API_KEY, OPENAI_API_KEY, PEXELS_API_KEY 등).
README 보안 안내: 기존 환경이면 `python -m pip install --upgrade 'pip>=26.2.2' 'certifi>=2026.10.19'` 실행 권장.

**사용**: OpenMontage 폴더에서 `claude` 실행 후
```
Make a 60-second animated explainer about how neural networks learn
```
참고: 기본 총예산 상한 $10, 단계마다(제안·대본·장면·소재·게시) 사람 승인을 받고 진행합니다.

---

## 10. Awesome Claude Video Skills — 영상 스킬 모음 목록 (설치 대상 아님)
GitHub: https://github.com/zhuyansen/awesome-claude-video-skills

- 약 756개 저장소를 종류별(프레임워크, 홍보·데모, 설명 영상, 편집, 쇼츠, 아바타, 모션그래픽 등) 표로 정리.
- 각 항목에 AgentSkillsHub 보안 등급(SAFE / CAUTION) 표시. 등급 기준은 README에 설명이 없습니다.
- 목록 자체는 설치하지 않습니다. 마음에 드는 항목의 GitHub에 들어가 그 README대로 설치합니다.
- 목록이 직접 테스트한 추천: explainroo, onetake, remotion-dev/skills.

---

## 초보자 추천 순서
1. **FFmpeg Skill** — `npx ffmpeg-skill setup` 한 줄, API 키 불필요
2. **HyperFrames** 또는 **Motion Skills** — `npx skills add ...` 한 줄
3. **Claude YouTube** — 채널 운영 상담용
4. Ghost Editor(맥 전용), OpenMontage(설정 많음), MotionClone(GPU·연구용 코드)은 익숙해진 뒤 시도
