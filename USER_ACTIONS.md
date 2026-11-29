# 외부 계정 설정

비밀값은 채팅에 보내지 말고 Git에서 제외된 프로젝트 루트 `.env`에 입력한다. 프로젝트 전용 DB 연결, 두 나라장터 서비스, 기업마당, NVIDIA 모델 응답을 검증했다. 웹앱은 로그인 없이 로컬에서 바로 열린다.

## 프로젝트 전용 Supabase 계정

1. 브라우저에서 `qowogus2848@gmail.com` 계정으로 로그인하고 https://supabase.com/dashboard/account/tokens 에서 개인 액세스 토큰을 만든다. 계정 인증은 소유자만 할 수 있다. 해당 프로젝트에 필요한 최소 권한을 부여한다.
2. 토큰을 `.env`의 `SUPABASE_ACCESS_TOKEN`에 입력하고, 값은 채팅에 보내지 말고 설정 완료만 알려준다. Bash에서는 프로젝트 전용 direnv 설정이 토큰을 적용하고 디렉터리를 나가면 이전 환경을 복원한다. 새 터미널부터 적용된다. 일반 `supabase login`은 기존 전역 계정을 덮어쓸 수 있으므로 사용하지 않는다.
3. https://supabase.com/dashboard 에서 KoreanPublicData 프로젝트의 Connect 메뉴에 있는 PostgreSQL 연결 문자열을 복사하고 비밀번호를 채워 `.env`의 `DATABASE_URL`에 입력한다. 연결 문자열에 비밀번호가 포함되므로 비밀로 취급한다. 특수문자는 URL 인코딩해야 할 수 있다.
4. 설정 후 에이전트가 비밀을 출력하지 않고 대상 프로젝트와 연결을 확인한다. 계정이 프로젝트에 접근할 권한이 있어야 한다.

## 공공데이터포털

`.env`에 인증키가 있지만 두 필수 서비스에서 실제 응답을 받았다. https://www.data.go.kr/data/15129394/openapi.do 와 https://www.data.go.kr/data/15129437/openapi.do 에서 각각 활용 승인을 확인한다. 운영 중 승인 기간과 일일 호출 한도는 포털에서 확인한다.

## NVIDIA LLM

https://build.nvidia.com/ 에서 발급한 NVIDIA API 키를 `.env`의 `LLM_API_KEY`에 입력한다. 현재 키로 실제 모델 응답과 인용 검증까지 확인했다. 계정의 잔여 무료 사용량은 제공자에서 확인한다. 모델 및 API 사용 조건과 한도는 NVIDIA 계정에서 확인한다. 유료 호출을 실행하기 전 비용을 확인한다.

## 기업마당

선택 사항이다. 현재 키로 지역별 공고를 조회했다. 필요 시 https://www.bizinfo.go.kr/apiDetail.do?id=bizinfoApi 에서 신청한다.
