"""공공데이터포털 CSV 3종 -> data.json

사용법: python build_data.py <ridership.csv> <congestion.csv> <coords.csv> <out.json>
  ridership : 15048032 서울교통공사_역별 일별 시간대별 승하차인원 (2025)
  congestion: 15071311 서울교통공사_지하철혼잡도정보 (20260930)
  coords    : 15099316 서울교통공사_1_8호선 역사 좌표 (20250814)
"""
import collections, csv, datetime, io, json, os, re, sys

# 2025년 평일 공휴일: 평일 평균에서 제외
HOLIDAYS = {"2025-01-01", "2025-01-27", "2025-01-28", "2025-01-29", "2025-01-30", "2025-03-03",
            "2025-05-05", "2025-05-06", "2025-06-03", "2025-06-06", "2025-08-15", "2025-10-03",
            "2025-10-06", "2025-10-07", "2025-10-08", "2025-10-09", "2025-12-25"}
DAYKEY = {"평일": "wd", "토요일": "sa", "일요일": "su"}


def load(path):
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp949")
    return [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]


def clean(name):
    name = re.sub(r"\(.*?\)", "", name).strip()
    return re.sub(r"(?<=[가-힣])[ES]$", "", name)   # 성수E, 응암S 등 지선 표기


def main(rid_path, con_path, crd_path, out_path):
    coords = {}
    for r in load(crd_path)[1:]:
        coords[r[2].strip()] = (float(r[4]), float(r[5]))

    sums = collections.defaultdict(lambda: [0] * 20)   # (역번호, day, 승하차)
    days = collections.defaultdict(set)                # (역번호, day) -> 날짜
    meta, dates = {}, set()
    for r in load(rid_path)[1:]:
        date, line, sid, name, kind = r[1], r[2], r[3].strip(), r[4], r[5]
        d = datetime.date.fromisoformat(date)
        if d.weekday() < 5:
            if date in HOLIDAYS:
                continue
            day = "wd"
        else:
            day = "sa" if d.weekday() == 5 else "su"
        values = [int(v.replace(",", "") or 0) for v in r[6:26]]
        if not any(values):          # 운행/집계가 없는 날은 평균에서 제외
            continue
        meta[sid] = (int(line[0]), clean(name))
        dates.add(date)
        days[(sid, day)].add(date)
        acc = sums[(sid, day, kind)]
        for i, v in enumerate(values):
            acc[i] += v

    con = collections.defaultdict(dict)                # 역번호 -> day -> 방향 -> [39]
    for r in load(con_path)[1:]:
        day, sid, direction = DAYKEY[r[0]], r[2].strip(), r[4]
        con[sid].setdefault(day, {})[direction] = [float(v) if v.strip() else None for v in r[5:44]]
        meta.setdefault(sid, (int(r[1][0]), clean(r[3])))

    # 공식 좌표 파일은 일부 역이 크게 어긋나 있어(용답 6.5km 등),
    # Kakao Local 검색 좌표(2026-12-21 조회)를 우선 사용
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "station_coords_kakao.json"), encoding="utf-8") as f:
        kakao = json.load(f)
    by_name = {}
    for sid, (lat, lng) in coords.items():
        if sid in meta:
            by_name.setdefault(meta[sid][1], (lat, lng))

    places, no_coord = {}, []
    for sid, (line, name) in sorted(meta.items(), key=lambda kv: (kv[1][0], int(kv[0]))):
        pos = kakao.get(name) or coords.get(sid) or by_name.get(name)
        if not pos:
            no_coord.append((sid, line, name))
            continue
        place = places.setdefault(name, {"name": name, "lat": pos[0], "lng": pos[1], "lines": {}})
        item = place["lines"].setdefault(line, {"line": line, "id": int(sid), "ride": {}, "con": {}})
        for day in ("wd", "sa", "su"):
            n = len(days.get((sid, day), ()))
            if n:
                item["ride"][day] = [[round(v / n) for v in sums[(sid, day, k)]] for k in ("승차", "하차")] + [n]
        for day, dirs in con.get(sid, {}).items():
            target = item["con"].setdefault(day, {})
            for direction, values in dirs.items():
                if direction in target:     # 본선/지선 값이 겹치면 큰 값
                    values = [max((v for v in pair if v is not None), default=None)
                              for pair in zip(target[direction], values)]
                target[direction] = values

    out_places = [dict(p, lines=[p["lines"][k] for k in sorted(p["lines"])]) for p in places.values()]
    out = {"ridershipPeriod": [min(dates), max(dates)], "congestionBasis": "2026-09-30",
           "places": out_places}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))

    print("places", len(out_places), "period", out["ridershipPeriod"])
    print("no coords:", no_coord)
    print("no ridership:", [(p["name"], l["line"]) for p in out_places for l in p["lines"] if not l["ride"]])


if __name__ == "__main__":
    main(*sys.argv[1:5])
