"""Keep a rolling 30-day queue with five local-service columns per day."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "content" / "columns.json"
KST = timezone(timedelta(hours=9))
SLOTS = ("09:00", "11:00", "13:00", "15:00", "18:00")

REGIONS = (
    ("인천 미추홀구", "michuhol"),
    ("인천 남동구", "namdong"),
    ("인천 연수구", "yeonsu"),
    ("인천 부평구", "bupyeong"),
    ("인천 계양구", "gyeyang"),
    ("인천 서구", "seo-gu"),
    ("인천 중구", "jung-gu"),
    ("인천 동구", "dong-gu"),
    ("인천 강화군", "ganghwa"),
    ("김포", "gimpo"),
    ("부천 원미구", "bucheon-wonmi"),
    ("부천 소사구", "bucheon-sosa"),
    ("시흥", "siheung"),
    ("안산 단원구", "ansan-danwon"),
    ("안산 상록구", "ansan-sangnok"),
    ("수원 영통구", "suwon-yeongtong"),
    ("수원 권선구", "suwon-gwonseon"),
    ("화성", "hwaseong"),
    ("광명", "gwangmyeong"),
    ("안양", "anyang"),
    ("군포", "gunpo"),
    ("의왕", "uiwang"),
    ("오산", "osan"),
    ("평택", "pyeongtaek"),
    ("파주", "paju"),
    ("고양", "goyang"),
    ("서울 강서구", "seoul-gangseo"),
    ("서울 양천구", "seoul-yangcheon"),
    ("서울 구로구", "seoul-guro"),
    ("인천 송도", "songdo"),
    ("인천 청라", "cheongna"),
    ("인천 구월동", "guwol"),
    ("인천 용현동", "yonghyeon"),
    ("인천 주안동", "juan"),
    ("김포 장기동", "gimpo-janggi"),
    ("시흥 배곧", "siheung-baegot"),
    ("부천 중동", "bucheon-jung"),
)

ANGLES = (
    ("ceiling", "아랫집 천장 누수탐지", "천장 얼룩의 위치와 물 사용 시점을 함께 기록해 바로 위 배관과 공용 배관을 나누어 보는 방법입니다."),
    ("bath", "욕실 누수탐지", "샤워 뒤 젖는 범위와 물을 쓰지 않을 때의 변화를 비교해 방수층·배수구·급수관을 구분하는 순서입니다."),
    ("heating", "보일러 난방 누수탐지", "보일러 압력 저하와 난방수 보충 주기를 기록해 바닥 속 난방관과 분배기 연결부를 확인하는 기준입니다."),
    ("meter", "수도계량기 누수탐지", "물을 모두 잠근 뒤 계량기 움직임을 확인하고 실내 배관과 땅속 급수관을 좁혀 가는 점검법입니다."),
    ("kitchen", "싱크대 누수탐지", "싱크대 하부장 물기와 냄새가 생기는 시점을 기록해 연결 호스·배수관·벽 속 배관을 나누어 살펴봅니다."),
    ("outdoor", "외벽 옥상 누수탐지", "비가 온 뒤 생긴 벽·천장 흔적을 실내 배관 누수와 외벽·옥상 유입으로 구분하는 현장 확인법입니다."),
    ("cost", "누수탐지 비용", "출장·탐지·보수 비용이 나뉘는 이유와 상담 전에 준비하면 좋은 사진·주소·증상 기록을 정리했습니다."),
    ("drain", "하수구 역류 누수", "물이 올라오는 위치와 사용 시점을 기록해 하수구 막힘, 배수관 문제, 급수 누수를 구분하는 방법입니다."),
    ("freeze", "동파 누수탐지", "동파가 의심될 때 밸브를 잠그고 전기·보일러 안전을 확인한 뒤 누수 위치를 좁히는 순서입니다."),
    ("ceiling", "빌라 누수탐지", "세대 배관과 공용 배관이 함께 지나는 빌라에서 누수 위치와 책임 범위를 섣불리 단정하지 않는 점검 기준입니다."),
    ("bath", "아파트 방수 누수", "아파트 욕실에서 샤워·배수·물 고임 뒤 젖는 시점을 비교해 방수층 손상 가능성을 확인하는 방법입니다."),
    ("cost", "누수 보험 서류", "누수 원인 사진, 작업 전·후 사진, 작업 내역서와 영수증을 준비해 보험 상담에 활용하는 순서입니다."),
)

def make_entry(day: date, day_index: int, slot_index: int) -> dict:
    region, region_slug = REGIONS[(day_index * len(SLOTS) + slot_index) % len(REGIONS)]
    topic, keyword, summary = ANGLES[(day_index + slot_index) % len(ANGLES)]
    slot = SLOTS[slot_index]
    slug = f"{region_slug}-{topic}-leak-detection-{day.strftime('%m%d')}-{slot.replace(':', '')}"
    return {
        "slug": slug,
        "region": region,
        "keyword": keyword,
        "publish_at": f"{day.isoformat()}T{slot}:00+09:00",
        "summary": summary,
        "topic": topic,
    }

def main() -> None:
    entries = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    existing_times = {item["publish_at"] for item in entries}
    start = datetime.now(KST).date() + timedelta(days=1)
    created = 0

    for day_index in range(30):
        day = start + timedelta(days=day_index)
        for slot_index in range(len(SLOTS)):
            publish_at = f"{day.isoformat()}T{SLOTS[slot_index]}:00+09:00"
            if publish_at in existing_times:
                continue
            entries.append(make_entry(day, day_index, slot_index))
            existing_times.add(publish_at)
            created += 1

    entries.sort(key=lambda item: item["publish_at"])
    DATA_PATH.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"created {created}; total {len(entries)} scheduled columns")

if __name__ == "__main__":
    main()
