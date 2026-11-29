# t18p 공고별 2주 MVP 검증 기록

각 디렉터리는 KoreanPublicData의 형제이며, 개별 README에 localhost 공고와 나라장터 첨부 링크, 원문 요구, 실행법을 기록했다. 입찰 공고 상세 링크는 HTTP 302를 반환했다. 사전규격 상세 데이터에는 직접 공고 페이지 링크가 없었다. 10건 모두 나라장터 첨부 본문을 추출해 요구사항을 확인했다.

| 번호 | 프로젝트와 원격 저장소 | main 커밋 | 단위 테스트 수 | 검증 결과 | 미검증 범위 |
|---|---|---|---:|---|---|
| 1 | [부경대 예산 근거 추적 대시보드](https://github.com/BackSong001/pknu-budget-trace) | `e0e15415bd83c9246f82c56f7923f762c08f8375` | 1 | 환입 포함 25%, 예산 0 산출 보류 | 대학 회계 DB·실장부 |
| 2 | [청정수소 인증 물량 이중사용 탐지](https://github.com/BackSong001/hydrogen-certificate-ledger) | `8d35b6725f0e46157caf4cf1a4967aa5aeac3581` | 1 | 40·60 분할 이전, 중복·초과 사용·재발급 거절 | 기관 거래·다중 작성자 |
| 3 | [교량 센서 데이터 품질 모니터](https://github.com/BackSong001/bridge-sensor-quality) | `20aebd6811aae830a5585b0c5846dc38f2d6d2f1` | 2 | 결측·고착·시간 역전 감지 지연 2·2·0초 | 센서 실측·구조 안전 |
| 4 | [RFID 문서 반출입 이벤트 판독기](https://github.com/BackSong001/rfid-document-events) | `1601fb95397cad4d55bd2a02ba958be4933a3ca3` | 1 | 외부 구역 판독 10회에서 반출 1건 | 실제 방향 리더 |
| 5 | [잔디 디봇 손상 영역 표시기](https://github.com/BackSong001/turf-divot-mask) | `69d3578fac7cc9fa52540eea2ee40939fb650a0b` | 2 | 합성 마스크 IoU 1/3, 빈 합집합 처리 | 허가된 실사진과 사람 주석 쌍 미확보 |
| 6 | [천안 행정 안내 근거 검색기](https://github.com/BackSong001/cheonan-guide-search) | `4a11eac003076af1caee20300ba10695ca2f2b9c` | 2 | 답변 인용 2/2, 무답 보류 3/3 | 새 공고와 자유문장 일반화 |
| 7 | [오답 원인별 분수 연습문제 추천](https://github.com/BackSong001/fraction-mistake-practice) | `7d8ea14e5c1f013042a3a30a8f3dcd8e312dd77b` | 2 | 작성 오답 6개에서 Hit@3 6/6 | 실제 학습 효과 |
| 8 | [QR 수료 배지 검증기](https://github.com/BackSong001/course-qr-badge) | `76c0f0cb310c290a1129335d31089d8049540ec6` | 1 | 정상·변조·취소 판정, QR 디코딩 및 로컬 HTTP 확인 | 교내 인증과 VC 상호운용 |
| 9 | [모의 간호 실습 녹음 체크리스트](https://github.com/BackSong001/nursing-audio-checklist) | `1c102058758992893118a849908cd670bb726949` | 2 | 합성 WAV·시각표 일치 2, 과검출·누락 0 | 동의된 실습 녹음 및 독립 교육자 라벨 미확보 |
| 10 | 관광 안내 변경사항 반영 검사기 · 로컬 `../tourism-guide-change-check` | `435539150d960c8015a2c186cc2a0443b96d9f2b` | 1 | 4개 응답에서 구정보 1건 탐지, 인용 단독 오류 검출 | 운영 챗봇 및 실시간 갱신 |

10개 커밋을 각각 새 디렉터리에 풀어 단위 테스트 15개 통과. 1~9번은 GitHub 비공개 설정과 원격 main SHA 일치를 확인했다. 10번은 GitHub가 단시간 저장소 생성 제한으로 최초 요청과 재시도를 거절해 원격 생성·푸시·확인을 완료하지 못했다. 외부 결제 없음.
