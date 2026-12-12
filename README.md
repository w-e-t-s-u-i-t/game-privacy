# 게임 개인정보처리방침

정전 복구와 이불 당구의 개인정보처리방침입니다. 전체 페이지와 게임별 페이지를 같은 자료에서 만듭니다.

| 앱 | GitHub Pages 경로 |
| --- | --- |
| 전체 방침 | `/game-privacy/` |
| 정전 복구 | `/game-privacy/blackout-puzzle/` |
| 이불 당구 | `/game-privacy/pajama-billiards/` |

GitHub Pages의 도메인은 `w-e-t-s-u-i-t.github.io`입니다. 로그인하지 않은 상태에서 게임별 URL이 열리는지 확인한 후 각 앱의 Play Console 앱 콘텐츠에 등록합니다.

## 방침 갱신

1. 새 게임은 `games/`에 게임별 JSON 파일을 추가합니다. 기존 게임의 처리 방식이 바뀌면 해당 파일과 개정일을 갱신합니다.
2. 저장하거나 외부로 보내는 정보, 이용 목적, 광고·동의·보관·삭제 방식이 실제 배포본과 일치하는지 확인합니다. 공통 문의처는 `publisher.json`에 둡니다.
3. GitHub 기본 브랜치 `main`에 확정된 변경 사항을 반영하면 GitHub Actions가 전체 방침과 각 게임 페이지를 다시 생성해 배포합니다. 파일명으로 페이지 경로를 정하므로 기존 이름을 유지합니다.

현재 생성기는 기기 저장 게임과 Google 보상형 테스트 광고 게임을 지원합니다. 새 게임에서 계정, 운영 서버, 결제 또는 다른 SDK를 사용한다면 실제 데이터 처리 방식에 맞는 구성을 추가합니다.

## 로컬 미리보기와 배포

```powershell
python -B build.py
```

`dist/index.html`을 브라우저에서 열면 미리보기를 볼 수 있습니다. GitHub 저장소의 **Settings → Pages → Build and deployment → Source**에서 **GitHub Actions**를 선택하면 워크플로를 사용할 수 있습니다.

[GitHub Pages 공식 안내](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) · [Google Play 사용자 데이터 정책](https://support.google.com/googleplay/android-developer/answer/10144311?hl=ko)
