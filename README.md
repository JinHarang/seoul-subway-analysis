# 서울 지하철 시간대별 승하차 · 혼잡도 분석

서울교통공사 1~8호선의 2025년 12월 25일 시간대별 승하차와 열차 혼잡도(2025-11-30 기준 일요일 값)를 지도와 차트로 봅니다.

사이트: https://jinharang.github.io/seoul-subway-analysis/

## 데이터
- [역별 일별 시간대별 승하차인원](https://www.data.go.kr/data/15048032/fileData.do) (서울교통공사)
- [지하철혼잡도정보](https://www.data.go.kr/data/15071311/fileData.do) (서울교통공사)
- 역 좌표: Kakao Local 검색 값

## 로컬 실행
`python -m http.server 8080` 실행 후 http://localhost:8080 접속

`data.json` 재생성 방법은 `build_data.py` 상단 설명을 참고하세요.
