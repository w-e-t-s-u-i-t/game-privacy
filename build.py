"""Generate a privacy policy index and stable, standalone pages for each game."""
import argparse
from datetime import date
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
GOOGLE_PRIVACY = "https://policies.google.com/privacy?hl=ko"
GITHUB_PRIVACY = "https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement"
PROFILES = {"local", "local-google-rewarded-test"}
COMMON_FIELDS = ("name", "package", "version", "revision_date", "summary", "profile", "saved_data")
ADS_FIELDS = ("ad_trigger", "ad_choice", "reward_record")


def read_json(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name}에 JSON 객체가 필요합니다.")
    return value


def load_games():
    games = {}
    packages = set()
    for source in sorted((ROOT / "games").glob("*.json")):
        slug = source.stem
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"페이지 경로로 사용할 수 없는 파일명입니다. {source.name}")
        game = read_json(source)
        fields = COMMON_FIELDS
        if game.get("profile") == "local-google-rewarded-test":
            fields += ADS_FIELDS
        missing = [field for field in fields if not isinstance(game.get(field), str) or not game[field].strip()]
        if missing:
            raise ValueError(f"{source.name}에 필요한 항목이 비어 있습니다. {', '.join(missing)}")
        if game["profile"] not in PROFILES:
            raise ValueError(f"{source.name}의 데이터 처리 방식에 맞는 방침을 build.py에 추가하세요.")
        if "offline_variant" in game:
            offline = game["offline_variant"]
            if (game["profile"] != "local-google-rewarded-test" or not isinstance(offline, dict)
                    or set(offline) != {"version", "behavior"}
                    or not all(isinstance(value, str) and value.strip() for value in offline.values())):
                raise ValueError(f"{source.name}에 오프라인 테스트판의 버전과 동작을 입력하세요.")
        date.fromisoformat(game["revision_date"])
        if game["package"] in packages:
            raise ValueError(f"중복 앱 패키지입니다. {game['package']}")
        packages.add(game["package"])
        games[slug] = game
    if not games:
        raise ValueError("games/에 앱별 개인정보처리방침 자료를 추가하세요.")
    return games


def contact_url(value):
    if re.fullmatch(r"[\w.!#$%&'*+/=?^_-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", value, re.ASCII):
        return "mailto:" + value
    url = urlsplit(value)
    if url.scheme == "https" and url.hostname and not (url.username or url.password) and not re.search(r"\s", value):
        return value
    return ""


def render_document(title, description, body, prefix, draft=False):
    robots = '<meta name="robots" content="noindex">' if draft else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="referrer" content="no-referrer">
  <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; base-uri 'none'; form-action 'none'">
  {robots}
  <title>{escape(title)}</title>
  <link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
  <header class="masthead"><div class="frame">
    <a class="overview" href="{prefix}index.html">게임별 방침</a>
    <h1>{escape(title)}</h1><p>{escape(description)}</p>
  </div></header>
  <main class="frame">{body}</main>
  <footer><div class="frame"><a href="{prefix}index.html">전체 개인정보처리방침</a></div></footer>
</body>
</html>
"""


def game_policy(slug, game):
    g = {key: escape(game[key]) for key in COMMON_FIELDS}
    offline = game.get("offline_variant")
    edition = f"{g['version']} 기준"
    offline_policy = ""
    ads_title = "광고와 동의 관리"
    if offline:
        edition = "Android 테스트판 기준"
        offline_policy = f"""
    <h3>오프라인 테스트판 · {escape(offline['version'])}</h3>
    <p>{escape(offline['behavior'])}</p>"""
        ads_title = f"Google 테스트 광고 후보판 · {g['version']}"
    ads = ""
    if game["profile"] == "local-google-rewarded-test":
        ads = f"""
    <h3>{ads_title}</h3>
    <p>{escape(game['ad_trigger'])}</p>
    <p>Google Mobile Ads SDK와 Google의 동의 관리 도구인 UMP를 이용합니다. Google은 광고 제공과 측정, 분석, 부정 이용 방지 등을 위해
    IP 주소와 그로부터 추정한 대략적인 위치, 앱 실행·탭·광고 시청 같은 상호작용, 성능과 오류 정보, 앱 세트 ID 등 기기 또는 계정 관련
    식별 정보를 처리할 수 있습니다. 광고 SDK의 데이터 전송에는 TLS가 사용됩니다. 이 앱은 Android 광고 ID 접근 권한을 요청하지 않습니다.</p>
    <p>{escape(game['ad_choice'])}</p>
    <p>{escape(game['reward_record'])} 웹판의 모의 광고는 기기에서 실행됩니다.</p>
    <p>Google에서 처리하는 광고 및 동의 관련 정보의 보관과 삭제는 Google의 정책을 따릅니다.
    게임 앱을 지운 뒤에도 Google이 이미 처리한 정보에는 Google의 삭제 절차가 적용됩니다.</p>
    <ul class="sources">
      <li><a href="{GOOGLE_PRIVACY}">Google 개인정보처리방침</a></li>
      <li><a href="https://policies.google.com/technologies/partner-sites?hl=ko">Google이 파트너 앱 정보를 처리하는 방법</a></li>
      <li><a href="https://policies.google.com/technologies/retention?hl=ko">Google의 데이터 보관과 삭제 안내</a></li>
    </ul>"""
    return f"""
  <article id="{slug}" aria-label="{g['name']} 개인정보처리방침">
    <h2>{g['name']}</h2>
    <p class="edition">{edition} · 작성일 <time datetime="{g['revision_date']}">{g['revision_date']}</time></p>
    <h3>이 기기에 저장하는 정보</h3>
    <p>게임은 회원 가입 없이 플레이할 수 있습니다. {g['saved_data']} 운영자는 별도 서버에 게임 진행 기록을 저장하지 않습니다.</p>
    <h3>게임 기록의 보관과 삭제</h3>
    <p>게임 기록은 새 기록이 저장되거나 이용자가 삭제할 때까지 기기에 보관됩니다.
    Android에서는 기기의 앱 저장 공간 데이터를 지우거나 앱을 삭제하세요. 웹에서는 이 게임의 브라우저 저장 데이터를 지울 수 있습니다.
    삭제한 기록은 복구할 수 없습니다.</p>
    {offline_policy}{ads}
  </article>"""


def common_policy(publisher, games):
    contact = publisher.get("privacy_contact", "")
    href = contact_url(contact)
    contact_html = "<p>공개용 개인정보 문의처 확인 중입니다.</p>"
    if href:
        contact_html = f'<p>개인정보 문의 <a href="{escape(href)}">{escape(contact)}</a></p>'
    fields = {
        key: escape(publisher.get(key, "").strip())
        for key in ("operator", "support_retention", "advertising_transfers")
    }
    operator = f"<p>운영자 {fields['operator']}</p>" if fields["operator"] else ""
    retention = f"<p>문의 내역의 보관과 삭제. {fields['support_retention']}</p>" if fields["support_retention"] else ""
    transfers = ""
    if fields["advertising_transfers"] and any(g["profile"] == "local-google-rewarded-test" for g in games):
        title = "광고 관련 국외 처리"
        if any("offline_variant" in game for game in games):
            title = "Google 테스트 광고 후보판의 국외 처리"
        transfers = f"<h3>{title}</h3><p>{fields['advertising_transfers']}</p>"
    return f"""
  <article id="inquiries">
    <h2>공통 안내</h2>
    <h3>이용자 권리와 문의</h3>
    {operator}{contact_html}
    <p>이용자와 법정대리인은 이 문의처로 개인정보의 열람, 정정, 삭제, 처리 정지 또는 동의 철회에 관해 문의할 수 있습니다.
    기기에만 저장된 게임 기록은 운영자가 원격으로 열람하거나 수정할 수 없습니다.</p>
    <p>문의 시 직접 제공한 회신 주소와 문의 내용을 확인과 답변에 사용합니다. 비밀번호나 인증번호는 보내지 마세요.</p>
    {retention}
    {transfers}
    <h3>이 방침 사이트의 방문 정보</h3>
    <p>이 사이트는 방침을 읽을 수 있는 정적 문서입니다. 운영자는 방문 추적 도구나 온라인 문의 양식을 설치하지 않습니다.
    호스팅 제공자 GitHub는 사이트 제공과 보안을 위해 접속 IP 주소 등 방문 정보를 처리할 수 있습니다.
    <a href="{GITHUB_PRIVACY}">GitHub 개인정보처리방침</a></p>
    <h3>방침 변경</h3>
    <p>게임이 추가되거나 처리 내용이 바뀌면 이 페이지와 해당 게임의 방침에 개정일을 표시합니다.</p>
  </article>"""


def build(publish):
    games = load_games()
    publisher = read_json(ROOT / "publisher.json")
    if publish:
        required = ["operator", "support_retention"]
        if any(game["profile"] == "local-google-rewarded-test" for game in games.values()):
            required.append("advertising_transfers")
        missing = [key for key in required
                   if not isinstance(publisher.get(key), str) or not publisher[key].strip()]
        if not contact_url(publisher.get("privacy_contact", "")):
            missing.append("privacy_contact")
        if missing:
            raise ValueError(f"공개용 publisher.json에 확인된 내용을 입력하세요. {', '.join(missing)}")
    draft_notice = "" if publish else '<p class="draft">공개 전 검토본 · 테스트 및 후보판 기준</p>'
    cards = "\n".join(
        f'<a class="game-link" href="{slug}/index.html"><strong>{escape(game["name"])}</strong>'
        f'<span>{escape(game["summary"])}</span></a>'
        for slug, game in games.items()
    )
    policies = {slug: game_policy(slug, game) for slug, game in games.items()}
    index_content = draft_notice + f'<nav class="game-nav" aria-label="게임별 개인정보처리방침">{cards}</nav>'
    index_content += "".join(policies.values()) + common_policy(publisher, games.values())
    files = {
        "index.html": render_document("개인정보처리방침", "게임을 선택하면 해당 게임의 방침을 바로 읽을 수 있습니다.", index_content, "", not publish),
        "style.css": (ROOT / "style.css").read_text(encoding="utf-8"),
        ".nojekyll": "",
    }
    for slug, game in games.items():
        content = draft_notice + policies[slug] + common_policy(publisher, (game,))
        files[f"{slug}/index.html"] = render_document(
            f"{game['name']} 개인정보처리방침", game["summary"], content, "../", not publish
        )
    if publish:
        links = "\n".join(f"{game['name']}\t/{slug}/" for slug, game in games.items())
        print("GitHub Pages 주소 뒤에 붙일 등록 경로")
        print(links)
    DIST.mkdir(exist_ok=True)
    unexpected = {path.relative_to(DIST).as_posix() for path in DIST.rglob("*") if path.is_file()} - files.keys()
    if unexpected:
        raise ValueError(f"dist 안에서 이전 생성 파일을 별도로 보관한 뒤 다시 빌드하세요. {', '.join(sorted(unexpected))}")
    for name, content in files.items():
        target = DIST / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    print(f"{len(games)}개 게임의 방침과 전체 페이지 생성 완료")


def package_source():
    inputs = (
        ROOT / "build.py", ROOT / "publisher.json", ROOT / ".gitignore", ROOT / "README.md",
        ROOT / ".github/workflows/pages.yml", ROOT / "style.css", *sorted((ROOT / "games").glob("*.json")),
    )
    archive_path = ROOT / "github-pages-source.zip"
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        for path in inputs:
            archive.write(path, path.relative_to(ROOT).as_posix())
    print(f"GitHub 저장소용 ZIP 생성 완료 · {archive_path.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="build with verified publication details")
    parser.add_argument("--package", action="store_true", help="save a source-only ZIP")
    args = parser.parse_args()
    try:
        build(args.publish)
        if args.package:
            package_source()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
