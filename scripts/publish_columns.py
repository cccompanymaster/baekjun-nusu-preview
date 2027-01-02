"""Publish scheduled local-service columns as static HTML.

The GitHub Actions workflow checks for due entries hourly. It turns only the
entries whose publish_at has arrived into crawlable HTML pages, updates the
column index, and refreshes the sitemap. No external API or secret is needed.
"""

from __future__ import annotations

import html
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "content" / "columns.json"
COLUMNS_DIR = ROOT / "columns"
SITEMAP_PATH = ROOT / "sitemap.xml"
RSS_PATH = ROOT / "rss.xml"
SITE_URL = "https://baekjunnusu.kr"
KST = timezone(timedelta(hours=9))

TOPICS = {
    "ceiling": {
        "label": "천장 누수",
        "images": [
            ("/assets/img/columns/ceiling-01.webp", "아파트 천장에 번진 누수 얼룩"),
            ("/assets/img/columns/ceiling-02.webp", "천장 모서리 벽체 열화상 점검"),
            ("/assets/img/columns/ceiling-03.webp", "천장 모서리 수분 측정"),
            ("/assets/img/columns/ceiling-04.webp", "벽체 젖은 범위 표시"),
        ],
        "checks": [
            "안전한 장소에서 천장 얼룩의 위치와 번진 범위를 촬영하기",
            "윗집에서 샤워나 세탁을 한 뒤 얼룩이 커지는지 시간 기록하기",
        ],
        "steps": [
            "피해 위치와 시작 시점을 먼저 확인합니다.",
            "윗집 욕실·난방·급수 배관과 공용 배관 가능성을 나누어 봅니다.",
            "청음·가스·열화상 등 증상에 맞는 장비로 범위를 좁힙니다.",
            "원인과 보수 범위, 비용을 설명한 뒤 동의를 받고 수리합니다.",
        ],
        "caution": "천장 얼룩 바로 위에 원인이 있다고 단정하면 불필요하게 벽이나 바닥을 열 수 있습니다. 물이 전기 설비 근처로 번졌다면 안전 조치를 먼저 하세요.",
    },
    "bath": {
        "label": "욕실 누수",
        "images": [
            ("/assets/img/columns/bath-01.webp", "욕실 배수구 주변 수분 측정"),
            ("/assets/img/columns/bath-02.webp", "욕실 하부장 배관 연결부"),
            ("/assets/img/columns/bath-03.webp", "샤워실 줄눈과 문턱 점검"),
            ("/assets/img/columns/bath-04.webp", "욕실 배수구와 줄눈 확인"),
        ],
        "checks": [
            "샤워 직후에만 젖는지 물을 쓰지 않아도 젖는지 나누어 보기",
            "줄눈·배수구·변기 주변의 물기를 마른 휴지로 확인하기",
            "아랫집 천장이나 벽에 같은 시간대 변화가 있는지 묻기",
        ],
        "steps": [
            "욕실 사용과 젖는 범위의 관계를 확인합니다.",
            "배수구·변기 연결부, 방수층, 급수·온수 배관을 구분합니다.",
            "필요한 부분만 장비로 탐지하여 철거 범위를 줄입니다.",
            "확인 결과를 사진과 함께 설명하고 보수 방법을 안내합니다.",
        ],
        "caution": "실리콘이나 줄눈을 덧바르는 것만으로 해결되지 않는 배관 누수도 있습니다. 젖는 범위가 반복해서 넓어지면 원인 확인을 먼저 받는 편이 안전합니다.",
    },
    "heating": {
        "label": "난방 배관 누수",
        "images": [
            ("/assets/img/columns/heating-01.webp", "난방 분배기 밸브 점검"),
            ("/assets/img/columns/heating-02.webp", "난방 바닥과 압력 점검 도구"),
            ("/assets/img/columns/heating-03.webp", "난방 바닥 열화상 점검"),
            ("/assets/img/columns/heating-04.webp", "난방 배관 압력계와 밸브"),
        ],
        "checks": [
            "보일러 압력 수치와 물을 보충한 날짜를 메모하기",
            "분배기 밸브·연결부 주변에 물기나 녹이 있는지 보기",
            "바닥 일부만 과하게 뜨겁거나 난방수 냄새가 나는지 확인하기",
        ],
        "steps": [
            "압력 저하가 얼마나 자주 반복되는지 기록합니다.",
            "보일러 내부, 분배기, 바닥 속 난방관을 구분합니다.",
            "청음과 열화상으로 의심 구간을 좁힙니다.",
            "수리 전에 열어야 할 범위와 비용을 먼저 설명합니다.",
        ],
        "caution": "압력이 떨어질 때마다 물만 보충하면 바닥 속 누수의 진행을 놓칠 수 있습니다. 압력 변화가 반복되면 기록을 가지고 상담하세요.",
    },
    "meter": {
        "label": "계량기 누수",
        "images": [
            ("/assets/img/columns/meter-01.webp", "외부 수도계량기함 점검"),
            ("/assets/img/columns/meter-02.webp", "싱크대 아래 수도계량기와 밸브"),
            ("/assets/img/columns/meter-03.webp", "젖은 흙 주변 계량기 점검"),
            ("/assets/img/columns/meter-04.webp", "공동 계량기 패널 확인"),
        ],
        "checks": [
            "수도꼭지·세탁기·정수기·보일러 급수를 모두 잠그기",
            "10분 동안 계량기의 숫자나 별 모양 바늘 움직임 보기",
            "변기 물탱크와 외부 수도꼭지처럼 놓치기 쉬운 곳도 확인하기",
        ],
        "steps": [
            "계량기 움직임과 물 사용 시간을 비교합니다.",
            "실내 노출 배관과 땅속 급수관 가능성을 나눕니다.",
            "필요한 구간에 맞는 탐지 장비로 위치를 좁힙니다.",
            "굴착이나 철거 전 확인 범위와 복구 방법을 협의합니다.",
        ],
        "caution": "계량기가 멈춰도 욕실 방수층이나 배수관에서 새는 경우가 있습니다. 반대로 계량기만으로 정확한 누수 위치를 알 수는 없으니 원인 판단은 현장 확인이 필요합니다.",
    },
    "kitchen": {
        "label": "싱크대 누수",
        "images": [
            ("/assets/img/columns/kitchen-01.webp", "싱크대 하부장 급수 연결부"),
            ("/assets/img/columns/kitchen-02.webp", "식기세척기 배수 연결부 점검"),
            ("/assets/img/columns/kitchen-03.webp", "싱크대 수전 급수호스 점검"),
            ("/assets/img/columns/kitchen-04.webp", "주방 하부장 수분 측정"),
        ],
        "checks": [
            "싱크대 아래장을 비우고 연결부를 마른 휴지로 닦기",
            "물을 틀 때만 젖는지 사용하지 않아도 젖는지 구분하기",
            "정수기·식기세척기·온수기 연결 호스도 함께 살펴보기",
        ],
        "steps": [
            "노출 연결부와 벽 속 배관 가능성을 나눕니다.",
            "물이 흐르는 시점과 아래장 젖는 위치를 비교합니다.",
            "필요하면 아랫집 피해 여부까지 함께 확인합니다.",
            "교체할 부품과 보수 범위를 구분해 안내합니다.",
        ],
        "caution": "하부장 바닥이 부풀었다면 물을 닦는 것만으로는 재발 원인을 확인하기 어렵습니다. 냄새나 곰팡이가 동반되면 사용을 줄이고 상담하세요.",
    },
    "outdoor": {
        "label": "옥외·땅속 누수",
        "images": [
            ("/assets/img/columns/outdoor-01.webp", "마당 젖은 바닥과 급수관 연결부"),
            ("/assets/img/columns/outdoor-02.webp", "외벽과 옥상 빗물 흔적"),
            ("/assets/img/columns/outdoor-03.webp", "빗물받이와 외벽 젖은 흔적"),
            ("/assets/img/columns/outdoor-04.webp", "땅속 급수관 확인 구간"),
        ],
        "checks": [
            "비가 오지 않아도 특정 바닥만 계속 젖는지 보기",
            "실내 물을 모두 잠근 뒤 계량기가 움직이는지 확인하기",
            "마당 수도꼭지·계량기함·건물 진입부 주변을 촬영하기",
        ],
        "steps": [
            "젖은 위치와 계량기 움직임을 함께 확인합니다.",
            "외부 수도꼭지, 계량기 이후 급수관, 건물 진입부를 나눕니다.",
            "소리와 압력 변화를 이용해 굴착 범위를 좁힙니다.",
            "굴착 전 복구 범위와 예상 작업을 설명합니다.",
        ],
        "caution": "젖은 흙만으로 땅속 누수를 단정할 수는 없습니다. 배수 불량이나 최근 물 사용 흔적도 있어 계량기와 함께 확인해야 합니다.",
    },
    "cost": {
        "label": "누수탐지 비용",
        "images": [
            ("/assets/img/columns/cost-01.webp", "누수 상담 전 사진과 점검표"),
            ("/assets/img/columns/cost-02.webp", "누수탐지 장비와 견적 준비"),
            ("/assets/img/columns/cost-03.webp", "현장 치수 확인과 상담 준비"),
            ("/assets/img/columns/cost-04.webp", "누수탐지 도구와 견적 자료"),
        ],
        "checks": [
            "젖은 곳과 시작 시점을 사진·메모로 남기기",
            "건물 종류와 물을 쓸 때 더 심해지는지 정리하기",
            "출장비·탐지비·보수비가 어떻게 나뉘는지 먼저 질문하기",
        ],
        "steps": [
            "전화로 증상과 동네, 건물 종류를 확인합니다.",
            "방문 전 확인할 범위와 비용 항목을 안내합니다.",
            "현장에서 원인 탐지 후 수리 필요 여부를 나눕니다.",
            "동의한 견적에 따라 보수와 복구를 진행합니다.",
        ],
        "caution": "누수탐지 비용은 배관 종류와 접근성, 필요한 장비에 따라 달라집니다. 현장을 보기 전 특정 금액만으로 판단하면 추가 비용 기준을 놓칠 수 있습니다.",
    },
    "drain": {
        "label": "하수구 역류",
        "images": [
            ("/assets/img/columns/drain-01.webp", "욕실 바닥 배수구 역류 점검"),
            ("/assets/img/columns/drain-02.webp", "싱크대 배수관 내시경 점검"),
            ("/assets/img/columns/drain-03.webp", "욕실 배수구 덮개 분리 점검"),
            ("/assets/img/columns/drain-04.webp", "외부 배수구와 젖은 바닥"),
        ],
        "checks": [
            "물이 올라오는 위치와 사용한 물의 종류를 기록하기",
            "싱크대·욕실·마당 배수구 중 어디가 먼저 반응하는지 보기",
            "역류한 물이 벽·천장으로 번지는지 사진 남기기",
        ],
        "steps": [
            "막힘인지 누수인지 물이 움직이는 방향을 확인합니다.",
            "세대 배수관과 공용 배수관 가능성을 구분합니다.",
            "필요한 경우 고압세척이나 배관 탐지를 선택합니다.",
            "재발 원인과 관리 방법까지 안내합니다.",
        ],
        "caution": "강한 약품을 반복해서 붓거나 철사로 무리하게 뚫으면 배관과 연결부가 손상될 수 있습니다. 역류가 반복되면 원인을 먼저 확인하세요.",
    },
    "freeze": {
        "label": "동파 누수",
        "images": [
            ("/assets/img/columns/freeze-01.webp", "겨울철 외부 급수관 보온 점검"),
            ("/assets/img/columns/freeze-02.webp", "동파 의심 배관과 밸브 점검"),
            ("/assets/img/columns/freeze-03.webp", "보온재로 감싼 동파 의심 배관"),
            ("/assets/img/columns/freeze-04.webp", "서리가 낀 계량기함 점검"),
        ],
        "checks": [
            "메인 밸브를 잠그고 전기 설비 주변 물기를 피하기",
            "얼어 있는 배관을 불로 직접 녹이지 않기",
            "녹은 뒤 물이 새는 지점과 계량기 움직임을 촬영하기",
        ],
        "steps": [
            "동파가 발생한 구간과 현재 물 사용 가능 여부를 확인합니다.",
            "계량기함·외부 수도·실내 연결부를 나누어 봅니다.",
            "해빙 후 압력과 누수 흔적을 점검합니다.",
            "교체나 보수가 필요한 부분만 견적에 반영합니다.",
        ],
        "caution": "동파 배관을 갑자기 가열하면 파열이 커질 수 있습니다. 메인 밸브를 잠근 뒤 안전하게 해빙·점검하세요.",
    },
}


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def load_entries() -> list[dict]:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def published_entries(entries: list[dict]) -> list[dict]:
    now = datetime.now(KST)
    return [
        item for item in entries
        if datetime.fromisoformat(item["publish_at"]).astimezone(KST) <= now
    ]


def page_shell(title: str, description: str, canonical: str, body: str, image: str = "") -> str:
    return f'''<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="index,follow">
<meta property="og:type" content="{'article' if image else 'website'}">
<meta property="og:locale" content="ko_KR">
<meta property="og:site_name" content="백준누수탐지공사">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{SITE_URL}{image or TOPICS["ceiling"]["images"][0][0]}">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{esc(canonical)}">
<link rel="alternate" type="application/rss+xml" title="백준누수탐지공사 최신 칼럼" href="/rss.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/css/fonts.css" as="style" onload="this.onload=null;this.rel='stylesheet'">
<noscript><link rel="stylesheet" href="/assets/css/fonts.css"></noscript>
<link rel="stylesheet" href="/assets/css/site.css">
</head>
<body>
<header class="hdr">
  <div class="wrap hdr__in">
    <a class="brand" href="/"><svg viewBox="0 0 26 26" aria-hidden="true"><path d="M13 2.5C9 8 5.5 12.2 5.5 16a7.5 7.5 0 0 0 15 0C20.5 12.2 17 8 13 2.5Z" fill="#2457C5"/><circle cx="13" cy="16" r="3.2" fill="#FF6B1A" stroke="#15191E" stroke-width="1.2"/></svg><span translate="no">백준누수탐지공사</span></a>
    <nav class="nav" aria-label="주요 메뉴"><a href="/">홈</a><a href="/columns/" aria-current="page">지역별 칼럼</a><a href="tel:01045812022">전화 상담</a></nav>
    <a class="btn btn--call hdr__call" href="tel:01045812022" aria-label="전화 상담 010-4581-2022"><span class="lbl">24시간 상담</span><span class="num hdr__num">010-4581-2022</span><span class="hdr__short" aria-hidden="true">전화</span></a>
  </div>
</header>
{body}
<footer class="ftr"><div class="wrap ftr__grid"><div class="ftr__brand"><img class="ftr__logo" src="/assets/media/logo-240.webp" width="96" height="96" alt="백준누수탐지공사 로고" loading="lazy"><strong>백준누수탐지공사</strong><p>누수 탐지와 보수, 하수구 고압세척, 누수 피해 복구</p></div><dl class="ftr__info"><dt>전화</dt><dd><a class="num" href="tel:01045812022">010-4581-2022</a></dd><dt>출동 지역</dt><dd>인천·경기 및 전국</dd><dt>이메일</dt><dd><a href="mailto:Baekjun_nusu@naver.com">Baekjun_nusu@naver.com</a></dd></dl><nav aria-label="정책"><a href="/">홈</a><a href="/privacy">개인정보처리방침</a></nav></div><div class="wrap"><p style="margin-top:24px">© 2026 백준누수탐지공사</p></div></footer>
</body>
</html>
'''


def article_images(item: dict, topic: dict) -> list[tuple[str, str]]:
    return [
        (
            f'/assets/img/columns/articles/{item["slug"]}-{index:02d}.webp',
            caption,
        )
        for index, (_, caption) in enumerate(topic["images"], start=1)
    ]


def gallery_html(images: list[tuple[str, str]]) -> str:
    figures = []
    # The hero already shows the first photo; keep the gallery to the remaining three.
    for path, caption in images[1:]:
        figures.append(f'<figure><img src="{path}" width="1200" height="900" alt="{esc(caption)}" loading="lazy" decoding="async"><figcaption>{esc(caption)}</figcaption></figure>')
    return "<div class=\"column-gallery\">" + "".join(figures) + "</div>"


def safety_and_photo_note(item: dict) -> tuple[str, str]:
    safety = ""
    photo_intro = "가까이서 찍은 증상 사진 한 장만으로는 위치 관계를 알기 어렵습니다. 젖은 부분의 확대 사진, 방·욕실·천장 전체가 보이는 사진, 계량기나 보일러 압력계 사진을 함께 남기면 상담과 방문 준비가 빨라집니다."
    if item["topic"] == "ceiling":
        safety = (
            "<p><strong>전기 안전:</strong> 젖은 전등이나 콘센트에는 가까이 가지 마세요. "
            "마른 곳에서 차단기에 안전하게 닿을 때만 전원을 차단하세요. "
            "차단기나 접근 경로가 젖었다면 직접 조작하지 말고, "
            "안전한 곳에서 관리실이나 전기 전문가에게 연락하세요.</p>"
        )
        photo_intro = (
            "사진은 안전이 확보된 곳에서만 찍으세요. "
            "안전한 거리에서 찍은 천장 얼룩과 방 전체 사진만으로도 위치를 설명하는 데 도움이 됩니다."
        )
    return safety, photo_intro


def article_html(item: dict) -> str:
    topic = TOPICS[item["topic"]]
    images = article_images(item, topic)
    title = item.get("headline") or f'{item["region"]} {item["keyword"]}, 현장에서 확인하는 순서'
    description = item["summary"] + " 백준누수탐지공사가 증상 기록부터 장비 탐지와 보수 전 확인사항까지 안내합니다."
    canonical = f'{SITE_URL}/columns/{item["slug"]}'
    published = datetime.fromisoformat(item["publish_at"]).astimezone(KST).strftime("%Y년 %m월 %d일")
    safety, photo_intro = safety_and_photo_note(item)
    checks = "".join(f"<li>{esc(value)}</li>" for value in topic["checks"])
    steps = "".join(f"<li>{esc(value)}</li>" for value in topic["steps"])
    schema = json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title,
        "description": description,
        "datePublished": item["publish_at"],
        "dateModified": item["publish_at"],
        "author": {"@type": "Organization", "name": "백준누수탐지공사"},
        "publisher": {"@type": "Organization", "name": "백준누수탐지공사"},
        "mainEntityOfPage": canonical,
        "image": SITE_URL + images[0][0],
    }, ensure_ascii=False)
    body = f'''<main class="column-article"><div class="wrap">
<div class="column-article__head"><p class="column-meta">{esc(item["region"])} · {esc(topic["label"])} · {published}</p><h1>{esc(title)}</h1><p class="column-article__lead">{esc(item["summary"])}</p></div>
<figure class="column-article__hero"><img src="{images[0][0]}" width="1200" height="900" alt="{esc(images[0][1])}" decoding="async"></figure>
<article class="column-article__body">{safety}<p>{esc(item["region"])}에서 누수 상담을 받을 때는 물이 젖은 위치만 말하는 것보다 언제, 어떤 물 사용 뒤, 얼마나 넓어졌는지를 함께 기록하는 것이 도움이 됩니다. 누수탐지는 보이는 흔적을 원인으로 단정하는 일이 아니라 배관 종류와 물의 이동 경로를 하나씩 좁혀 가는 과정입니다.</p>
<h2>상담 전에 먼저 기록할 것</h2><ul>{checks}</ul>
<h2>{esc(item["region"])} 현장에서 확인하는 순서</h2><ol>{steps}</ol>
<h2>사진을 3~4장 남기면 좋은 이유</h2><p>{esc(photo_intro)} 아래 이미지는 증상별 확인 위치를 이해하기 위한 안내 사진입니다.</p>{gallery_html(images)}
<h2>급할 때 주의할 점</h2><p>{esc(topic["caution"])}</p>
<div class="column-cta"><strong>증상과 지역을 알려주시면 방문 필요 여부부터 함께 판단합니다.</strong><p>24시간 전화 상담 · 인천·경기 및 전국 출동</p><a class="btn btn--call" href="tel:01045812022">010-4581-2022 전화 상담</a></div>
<a class="column-back" href="/columns/">← 지역별 누수 칼럼 목록</a></article></div></main><script type="application/ld+json">{schema}</script>'''
    return page_shell(title, description, canonical, body, images[0][0])


def index_html(entries: list[dict]) -> str:
    cards = []
    links = []
    for item in sorted(entries, key=lambda x: x["publish_at"], reverse=True):
        topic = TOPICS[item["topic"]]
        images = article_images(item, topic)
        title = item.get("headline") or f'{item["region"]} {item["keyword"]}, 현장에서 확인하는 순서'
        published = datetime.fromisoformat(item["publish_at"]).astimezone(KST).strftime("%Y.%m.%d")
        links.append({
            "@type": "ListItem", "position": len(links) + 1,
            "name": title, "url": f'{SITE_URL}/columns/{item["slug"]}',
        })
        cards.append(f'''<article class="column-card"><a class="column-card__image" href="/columns/{item["slug"]}"><img src="{images[0][0]}" width="1200" height="900" alt="{esc(images[0][1])}" loading="lazy" decoding="async"></a><div class="column-card__body"><p class="column-card__meta">{esc(item["region"])} · {published}</p><h2><a href="/columns/{item["slug"]}">{esc(title)}</a></h2><p>{esc(item["summary"])}</p><div class="column-tags"><span>{esc(item["keyword"])}</span><span>누수탐지 칼럼</span></div></div></article>''')
    body = f'''<main class="column-page"><div class="wrap"><header class="column-page__head"><p class="column-meta">백준누수탐지공사 내부 칼럼</p><h1>지역별 누수 증상과<br>확인 순서를 기록합니다.</h1><p>인천·경기 지역을 중심으로 천장·욕실·난방·계량기 누수 증상을 정리합니다. 상담 전 사진과 메모를 준비하는 데 참고하세요.</p></header><section class="column-list" aria-label="지역별 누수 칼럼">{"".join(cards)}</section></div></main>'''
    schema = json.dumps({
        "@context": "https://schema.org", "@type": "CollectionPage",
        "name": "지역별 누수탐지 칼럼", "url": f"{SITE_URL}/columns/",
        "mainEntity": {"@type": "ItemList", "itemListElement": links},
    }, ensure_ascii=False).replace("<", r"\u003c")
    body += f'<script type="application/ld+json">{schema}</script>'
    return page_shell("지역별 누수탐지 칼럼 | 백준누수탐지공사", "인천·경기 지역별 누수탐지 칼럼. 천장·욕실·난방·계량기 누수 증상과 상담 전 확인 순서를 정리합니다.", f"{SITE_URL}/columns/", body)


def cdata(value: str) -> str:
    return value.replace("]]>", "]]]]><![CDATA[>")


def rss_content(item: dict, topic: dict) -> str:
    safety, photo_intro = safety_and_photo_note(item)
    safety_and_photo = f"{safety}<p>{esc(photo_intro)}</p>" if safety else ""
    photo_set = article_images(item, topic)
    title = item.get("headline") or f'{item["region"]} {item["keyword"]}, 현장에서 확인하는 순서'
    checks = "".join(f"<li>{esc(value)}</li>" for value in topic["checks"])
    steps = "".join(f"<li>{esc(value)}</li>" for value in topic["steps"])
    images_html = "".join(
        f'<p><img src="{SITE_URL}{path}" alt="{esc(caption)}"></p>'
        for path, caption in photo_set
    )
    return (
        f"<p><strong>{esc(title)}</strong></p>"
        f"{safety_and_photo}<p>{esc(item['summary'])}</p>"
        f"<p>{esc(item['region'])}에서 누수 상담을 받을 때는 물이 젖은 위치와 "
        "물 사용 시점, 번진 범위를 함께 기록하는 것이 도움이 됩니다.</p>"
        f"<h2>상담 전에 먼저 기록할 것</h2><ul>{checks}</ul>"
        f"<h2>현장에서 확인하는 순서</h2><ol>{steps}</ol>"
        f"<h2>주의할 점</h2><p>{esc(topic['caution'])}</p>"
        f"{images_html}"
        f"<p>백준누수탐지공사 · 인천·경기 및 전국 출동 · "
        f'<a href="tel:01045812022">010-4581-2022</a></p>'
    )


def write_rss(entries: list[dict]) -> None:
    latest = sorted(entries, key=lambda x: x["publish_at"], reverse=True)[:50]
    items = []
    for item in latest:
        topic = TOPICS[item["topic"]]
        title = item.get("headline") or f'{item["region"]} {item["keyword"]}, 현장에서 확인하는 순서'
        link = f'{SITE_URL}/columns/{item["slug"]}'
        pub_date = datetime.fromisoformat(item["publish_at"]).astimezone(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
        content = cdata(rss_content(item, topic))
        items.append(
            f"""    <item>
      <title>{esc(title)}</title>
      <link>{link}</link>
      <guid isPermaLink="true">{link}</guid>
      <description><![CDATA[{content}]]></description>
      <content:encoded><![CDATA[{content}]]></content:encoded>
      <pubDate>{pub_date}</pubDate>
    </item>"""
        )
    now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>백준누수탐지공사 최신 칼럼</title>
    <link>{SITE_URL}/columns/</link>
    <description>인천·경기 지역별 누수 증상과 확인 순서를 정리한 백준누수탐지공사 최신 칼럼입니다.</description>
    <language>ko</language>
    <atom:link href="{SITE_URL}/rss.xml" rel="self" type="application/rss+xml"/>
    <lastBuildDate>{now}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""
    RSS_PATH.write_text(rss, encoding="utf-8")


def write_sitemap(entries: list[dict]) -> None:
    # The canonical URLs changed on this date. Do not re-date older articles on each run.
    corrected = "2026-12-07"
    articles = [
        (f'/columns/{item["slug"]}', max(corrected, datetime.fromisoformat(item["publish_at"]).astimezone(KST).date().isoformat()))
        for item in sorted(entries, key=lambda x: x["publish_at"])
    ]
    urls = [("/", corrected), ("/columns/", max((date for _, date in articles), default=corrected)), *articles]
    rows = [f"  <url><loc>{SITE_URL}{path}</loc><lastmod>{date}</lastmod></url>" for path, date in urls]
    SITEMAP_PATH.write_text("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">\n" + "\n".join(rows) + "\n</urlset>\n", encoding="utf-8")


def main() -> None:
    entries = load_entries()
    live = published_entries(entries)
    COLUMNS_DIR.mkdir(exist_ok=True)
    (COLUMNS_DIR / "index.html").write_text(index_html(live), encoding="utf-8")
    for item in live:
        path = COLUMNS_DIR / f'{item["slug"]}.html'
        # Preserve the committed archive during the January 3 editorial handoff.
        # A delayed, still-missing earlier page can be generated the usual way.
        if path.exists() and datetime.fromisoformat(item["publish_at"]) < datetime.fromisoformat("2027-01-03T09:00:00+09:00"):
            continue
        path.write_text(article_html(item), encoding="utf-8")
    write_sitemap(live)
    write_rss(live)
    print(f"published {len(live)} of {len(entries)} scheduled columns")


if __name__ == "__main__":
    main()

