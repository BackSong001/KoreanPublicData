# API
FastAPI의 /docs에서 요청 스키마를 볼 수 있다. Next.js에서는 아래 경로 앞에 /api를 붙인다. 업무 API는 로컬 개인용이며 세션 없이 호출한다.

| 메서드·경로 | 동작 |
|---|---|
| GET /config | Mock 여부 |
| GET /documents | 검색·필터·정렬·페이지, 분야별 집계 및 갱신 시각 |
| GET /documents/{id} | 요구 원문·근거·현재 검증안과 개인 메모 |
| POST /documents | 기업 공개 RFP 링크·발췌·기관·현장 입력 |
| PUT, DELETE /saved/{id} | 서버가 확인한 소유자의 메모·상태 저장 또는 삭제 |
| POST /jobs | bid, pre, biz, idea 중 한 작업을 비동기 요청. 중복 실행은 409, 일일 한도는 429 |
| GET /jobs | 최근 100건의 상태, 오류 종류, 사용량과 재시도 입력 |
