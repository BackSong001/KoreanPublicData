"use client";
import { useEffect, useState } from "react";
type Idea = {
  title: string;
  quote: string;
  week2: string;
  strength: string;
  weeks: number;
  [key: string]: unknown;
};
type Doc = {
  fit:{track:string;quote:string};
  id: string;
  title: string;
  org: string;
  org_regions?: string[];
  industry: string;
  regions: string[];
  region_basis: string;
  source: string;
  customer: string;
  strength: string;
  description: string;
  location: string;
  url: string | null;
  published: string | null;
  budget: string | null;
  deadline: string | null;
  saved: [string, string] | null;
  idea: Idea | null;
  attachments: { url: string; name: string; status?: string }[];
};
type Job = {
  id: string;
  status: string;
  started: string;
  kind: string;
  detail: { kind: string; doc_id: string; days: number; result?: object };
};
const menu = [
  ["/", "오늘의 후보"],
  ["/problems", "수요 탐색"],
  ["/ideas", "사업 검증안"],
  ["/saved", "관심 목록"],
  ["/admin", "수집 관리"],
];
const labels: Record<string, string> = {
  buyer: "구매 결정자 가설",
  user: "실사용자",
  hypothesis: "사업 가설",
  price: "과금 가설",
  data: "필요 데이터",
  week2: "2주 실험",
  week4: "4주 확장",
  metric: "성공 · 중단 기준",
  interview: "첫 인터뷰 질문",
  risk: "미확인 사항",
  edge: "엣지 전환 조건",
  cost: "비용 추정",
  stack: "기술 스택",
  difficulty: "난이도",
  weeks: "예상 주 수",
};
const source: Record<string, string> = {
  company: "기업 공개 RFP",
  bid: "나라장터 입찰",
  pre: "나라장터 사전규격",
  biz: "기업마당 지원사업",
};
const strength: Record<string, string> = {
  DIRECT: "직접 근거",
  INFERRED: "간접 근거",
  INSUFFICIENT: "근거 확인 필요",
};
const date = (s: string | null) => (s ? s.slice(0, 10) : "미제공");
function fields(f: HTMLFormElement) {
  return Object.fromEntries(new FormData(f).entries()) as Record<
    string,
    string
  >;
}
export default function Desk({ path }: { path: string[] }) {
  const view = path[0] || "",
    id = path[1],
    home = !view;
  const [mock, M] = useState(false),
    [ready, R] = useState(false),
    [items, I] = useState<Doc[]>([]),
    [doc, D] = useState<Doc | null>(null),
    [total, N] = useState(0),
    [counts,Counts]=useState<Record<string,number>>({}), [updated,Updated]=useState<string|null>(null),
    [jobs, J] = useState<Job[]>([]),
    [error, E] = useState(""),
    [msg, S] = useState(""),
    [query, Q] = useState(""),
    [page, P] = useState(1),
    [reload, U] = useState(0),
    [selected, C] = useState<Doc[]>([]),
    [busy, B] = useState(false);
  const refresh = () => U((x) => x + 1);
  async function api(route: string, method = "GET", body?: unknown) {
    const r = await fetch("/api/" + route, {
      method,
      cache: "no-store",
      headers: {
        "Content-Type": "application/json",
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!r.ok) {
      const e = await r.json().catch(() => ({}));
      throw Error(
        typeof e.detail === "string"
          ? e.detail
          : "요청 실패 (" + r.status + ")",
      );
    }
    return r.json();
  }
  useEffect(() => {
    api("config").then(c => { M(c.mock); R(true); }).catch(e => E(e.message));
  }, []);
  useEffect(() => {
    if (!ready) return;
    let active = true;
    E("");
    const req = id
      ? api("documents/" + encodeURIComponent(id))
      : view === "admin"
        ? api("jobs")
        : api(
            "documents?" +
              query +
              "&page=" +
              page +
              (view === "saved" ? "&sort=saved" : ""),
          );
    req
      .then((x) => {
        if (!active) return;
        if (id) D(x);
        else if (view === "admin") J(x);
        else {
          I(x.items);
          N(x.total);Counts(x.industries || {});Updated(x.updated);
        }
      })
      .catch((e) => active && E(e.message));
    return () => {
      active = false;
    };
  }, [ready, id, view, query, page, reload]);
  async function act(fn: () => Promise<unknown>, message = "저장했습니다") {
    B(true);
    E("");
    S("");
    try {
      await fn();
      S(message);
      refresh();
    } catch (e) {
      E((e as Error).message);
    } finally {
      B(false);
    }
  }
  async function task(kind: string, doc_id = "", days = 1) {
    await act(async () => {
      const x = await api("jobs", "POST", { kind, doc_id, days });
      if (x.cached) return;
      S("작업을 진행하고 있습니다");
      for (let i = 0; i < 120; i++) {
        await new Promise((r) => setTimeout(r, 1000));
        const j = ((await api("jobs")) as Job[]).find((j) => j.id === x.id);
        if (j?.status === "실패")
          throw Error("작업 실패 · " + JSON.stringify(j.detail.result));
        if (j?.status === "완료") return;
      }
      throw Error("작업이 계속되고 있습니다. 수집 관리에서 확인하세요.");
    }, "완료했습니다");
  }
  function card(d: Doc) {
    return (
      <article key={d.id}>
        <small>
          {d.regions.join(" · ") || "지역 미확인"}　/　{d.industry}
        </small>
        <h3>
          <a href={"/problems/" + d.id}>{d.title}</a>
        </h3>
        <p>
          {d.org} · {d.customer} · {d.fit.track}
        </p>
        <div className="tags">
          {source[d.source]}　·　{strength[d.strength]}
        </div>
        {home && (
          <>
            <p>기술 요구 근거 · {d.fit.quote}</p>
            <p>
              <b>첫 실험</b>　{d.idea?.week2 || "검증안 생성 후 확인"}
            </p>
            <p>
              <b>미확인</b>　
              {String(d.idea?.risk || "현장 데이터 접근과 지불 의향")}
            </p>
          </>
        )}
        {view === "saved" && (
          <label>
            <input
              type="checkbox"
              checked={selected.some((x) => x.id === d.id)}
              onChange={(e) =>
                C(
                  e.target.checked
                    ? [...selected, d]
                    : selected.filter((x) => x.id !== d.id),
                )
              }
            />{" "}
            비교 선택
          </label>
        )}
        {view === "ideas" && <a href={"/ideas/" + d.id}>검증안 열기</a>}
      </article>
    );
  }
  const idea = doc?.idea;
  const md =
    doc && idea
      ? "# " +
        idea.title +
        "\n\n" +
        Object.entries(labels)
          .map(([k, l]) => "## " + l + "\n" + idea[k])
          .join("\n\n") +
        "\n\n근거: " +
        idea.quote +
        "\n" +
        (doc.url || "테스트 자료 또는 링크 미제공")
      : "";
  return (
    <>
      <header>
        <a className="brand" href="/">
          ◉ ProblemRadar
        </a>
        <nav>
          {menu.map(([u, l]) => (
            <a
              key={u}
              aria-current={
                (view ? "/" + view : "/") === u ? "page" : undefined
              }
              href={u}
            >
              {l}
            </a>
          ))}
        </nav>
        <small>{mock ? "Mock · 테스트 데이터" : "개인 연구실"}</small>
      </header>
      <main>
        {error && <p role="alert">{error}</p>}
        {msg && <p role="status">{msg}</p>}
        {!ready ? (
          <p>연결 중…</p>
        ) : (
          <>
            {home && (
              <section className="hero">
                <div>
                  <small>부산 / 경남 / 울산</small>
                  <h1>동남권 창업 관측소</h1>
                  <p>
                    소프트웨어·임베디드로 구현하거나 산업 현장에 AI를 적용할 수 있는 요구를 찾습니다.
                  </p>
                  <a className="button" href="/problems">
                    수요 탐색 열기 ↗
                  </a>
                </div>
                <div className="radar" aria-hidden="true">
                  <i />
                  <b />
                  <em />
                </div>
              </section>
            )}
            {!id && view !== "admin" && (
              <>
                <h2>
                  {home
                    ? "우선 검토할 후보"
                    : menu.find((x) => x[0] === "/" + view)?.[1]}
                </h2>
                {home && <aside className="overview"><strong>수요 {total}건</strong> {Object.entries(counts).map(([k,n])=><span key={k}>{k} {n}</span>)} <small>최근 갱신 {date(updated)}</small></aside>}
                {view === "problems" && (
                  <details>
                    <summary>기업 공개 RFP 등록</summary>
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        const data = fields(e.currentTarget);
                        act(() => api("documents", "POST", data));
                      }}
                    >
                      {[
                        ["title", "요구사항 제목"],
                        ["org", "기업명"],
                        ["url", "공개 원문 URL"],
                      ].map(([k, l]) => (
                        <label key={k}>
                          {l}
                          <input
                            name={k}
                            required
                            type={k === "url" ? "url" : "text"}
                          />
                        </label>
                      ))}
                      <label>
                        현장 지역
                        <select name="site">
                          {["미확인", "부산", "경남", "울산"].map((x) => (
                            <option key={x}>{x}</option>
                          ))}
                        </select>
                      </label>
                      <label>
                        원문 발췌
                        <textarea name="description" required minLength={8} />
                      </label>
                      <button>원문 등록</button>
                    </form>
                  </details>
                )}
                <form
                  className="filters"
                  onSubmit={(e) => {
                    e.preventDefault();
                    const v = fields(e.currentTarget);
                    Q(
                      new URLSearchParams(
                        Object.entries(v).filter((x) => x[1]),
                      ).toString(),
                    );
                    P(1);
                  }}
                >
                  <input
                    name="search"
                    placeholder="문제·기관·키워드 검색"
                    aria-label="검색어"
                  />
                  {Object.entries({
                    region: ["부산", "경남", "울산"],
                    customer: ["B2G", "B2B", "정책 신호"],
                    ...(home
                      ? {}
                      : {
                          industry: [
                            "항만·물류",
                            "조선·해양",
                            "제조·설비",
                            "안전",
                            "데이터·IT",
                            "기타",
                          ],
                          strength: Object.keys(strength),
                          sort: ["fit", "recent"],
                        }),
                  }).map(([k, vs]) => (
                    <select name={k} key={k} aria-label={k}>
                      <option value="">
                        {
                          {
                            region: "전체 지역",
                            customer: "전체 고객",
                            industry: "전체 산업",
                            strength: "근거 수준",
                            sort: "추천순",
                          }[k]
                        }
                      </option>
                      {vs.map((v) => (
                        <option value={v} key={v}>
                          {strength[v] ||
                            (
                              { fit: "추천순", recent: "최신순" } as Record<
                                string,
                                string
                              >
                            )[v] ||
                            v}
                        </option>
                      ))}
                    </select>
                  ))}
                  {view === "problems" && (
                    <>
                      {[
                        ["org", "기관"],
                        ["tech", "기술"],
                        ["min_budget", "최소 예산"],
                        ["max_budget", "최대 예산"],
                      ].map(([k, l]) => (
                        <input
                          key={k}
                          name={k}
                          aria-label={l}
                          placeholder={l}
                          type={k.includes("budget") ? "number" : "text"}
                        />
                      ))}
                      <label>
                        <input name="max_weeks" value="4" type="checkbox" />
                        4주 이내
                      </label>
                    </>
                  )}
                  <button>검색</button>
                </form>
                <div className="grid">
                  {(home ? items.slice(0, 3) : items).map(card)}
                </div>
                {!items.length && <p>조건에 맞는 자료가 없습니다.</p>}
                {!home && total > 20 && (
                  <p>
                    <button disabled={page === 1} onClick={() => P(page - 1)}>
                      이전
                    </button>{" "}
                    {page} / {Math.ceil(total / 20)}{" "}
                    <button
                      disabled={page * 20 >= total}
                      onClick={() => P(page + 1)}
                    >
                      다음
                    </button>
                  </p>
                )}
                {selected.length > 0 && (
                  <>
                    <h2>후보 비교</h2>
                    <div className="grid">
                      {selected.map((d) => (
                        <article key={d.id}>
                          <h3>{d.title}</h3>
                          <p>
                            {d.org} · {strength[d.strength]}
                          </p>
                          <p>{d.idea?.week2 || "실험 미정"}</p>
                          <p>{d.saved?.join(" · ")}</p>
                        </article>
                      ))}
                    </div>
                  </>
                )}
              </>
            )}
            {id && doc && (
              <>
                <small>
                  {doc.customer} / {doc.industry}
                </small>
                <h1>{doc.title}</h1><p><strong>{doc.fit.track}</strong> · 선별 근거 “{doc.fit.quote}”</p>
                <section>
                  <h2>원문 사실</h2>
                  <p>
                    {doc.org} · {source[doc.source]} ·{" "}
                    {strength[idea?.strength || doc.strength]}
                  </p>
                  <p>
                    {doc.regions.join(", ") || "지역 미확인"} (
                    {doc.region_basis})　기관명 지역 단서{" "}
                    {doc.org_regions?.join(", ") || "미확인"}　 게시{" "}
                    {date(doc.published)}　마감 {date(doc.deadline)}　예산{" "}
                    {doc.budget
                      ? Number(doc.budget).toLocaleString() + "원"
                      : "미제공"}
                  </p>
                  <blockquote>
                    {idea?.quote || doc.description || doc.title}
                  </blockquote>
                  <small>
                    {doc.location} ·{" "}
                    {doc.source === "company"
                      ? "등록자 발췌, 외부 원문 대조 필요"
                      : "수집 자료"}
                  </small>
                  <p>
                    {!doc.url && !mock && doc.source === "pre" && (
                      <a href="https://www.data.go.kr/data/15129437/openapi.do">
                        사전규격 제공처 · {doc.id.slice(4)}
                      </a>
                    )}
                    {doc.url && (
                      <a href={doc.url} target="_blank" rel="noreferrer">
                        원본 공고 열기 ↗
                      </a>
                    )}
                  </p>
                  {doc.attachments.map((a, i) => (
                    <p key={i}>
                      <a href={a.url}>{a.name} ↗</a> {a.status || "링크 보존"}
                    </p>
                  ))}
                </section>
                <section className="idea">
                  <h2>사업 가설과 검증 실험</h2>
                  {idea ? (
                    <>
                      <h3>{idea.title}</h3>
                      <dl>
                        {Object.entries(labels).map(([k, l]) => (
                          <div key={k}>
                            <dt>{l}</dt>
                            <dd>{String(idea[k])}</dd>
                          </div>
                        ))}
                      </dl>
                      <button
                        onClick={() =>
                          act(
                            () => navigator.clipboard.writeText(md),
                            "복사했습니다",
                          )
                        }
                      >
                        복사
                      </button>{" "}
                      <a
                        download="사업검증안.md"
                        href={
                          "data:text/markdown;charset=utf-8," +
                          encodeURIComponent(md)
                        }
                      >
                        Markdown 내보내기
                      </a>
                    </>
                  ) : (
                    <button disabled={busy} onClick={() => task("idea", id)}>
                      검증안 생성
                    </button>
                  )}
                </section>
                <form
                  key={String(doc.saved)}
                  onSubmit={(e) => {
                    e.preventDefault();
                    const v = fields(e.currentTarget);
                    act(() => api("saved/" + id, "PUT", v));
                  }}
                >
                  <h2>관심 문제</h2>
                  <select
                    aria-label="관심 상태"
                    name="status"
                    defaultValue={doc.saved?.[1]}
                  >
                    {["발견", "인터뷰 예정", "실험 중", "보류"].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                  <textarea
                    aria-label="개인 메모"
                    name="note"
                    placeholder="인터뷰 기록과 다음 할 일"
                    defaultValue={doc.saved?.[0]}
                  />
                  <button>관심 목록에 저장</button>{" "}
                  {doc.saved && (
                    <button
                      type="button"
                      onClick={() =>
                        act(() => api("saved/" + id, "DELETE"), "삭제했습니다")
                      }
                    >
                      목록에서 삭제
                    </button>
                  )}
                </form>
              </>
            )}
            {view === "admin" && (
              <>
                <h1>수집 관리</h1>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const v = fields(e.currentTarget);
                    task(v.kind, "", Number(v.days));
                  }}
                >
                  <select name="kind" aria-label="자료 출처">
                    {["bid", "pre", "biz"].map((k) => (
                      <option key={k} value={k}>
                        {source[k]}
                      </option>
                    ))}
                  </select>
                  <label>
                    최근 일수
                    <input
                      name="days"
                      type="number"
                      min="1"
                      max="28"
                      defaultValue="1"
                    />
                  </label>
                  <button disabled={busy}>수집 실행</button>
                </form>
                <h2>작업 이력</h2><p>최근 {jobs.length}건 중 완료 {jobs.filter(j=>j.status==="완료").length}건 · 실패 {jobs.filter(j=>j.status==="실패").length}건</p>
                {jobs.length === 0 && <p>기록된 작업이 없습니다.</p>}
                {jobs.map((j) => (
                  <article key={j.id}>
                    <strong>
                      {source[j.kind] || "아이디어 분석"} · {j.status}
                    </strong>
                    <p>
                      {j.started}　{JSON.stringify(j.detail.result || {})}
                    </p>
                    {j.status === "실패" && (
                      <button
                        disabled={busy}
                        onClick={() =>
                          task(j.kind, j.detail.doc_id, j.detail.days)
                        }
                      >
                        재시도
                      </button>
                    )}
                  </article>
                ))}
              </>
            )}
          </>
        )}
      </main>
    </>
  );
}
