import { test, expect } from "@playwright/test";
test("기업 원문에서 개인 검증안과 비교까지", async ({ page }) => {
  const title = "브라우저 검증용 물류 요구사항";
  await page.goto("/problems");
  await page.getByText("기업 공개 RFP 등록").click();
  await page.getByLabel("요구사항 제목").fill(title);
  await page.getByLabel("기업명").fill("가상 실험 기업");
  await page.getByLabel("공개 원문 URL").fill("https://example.org/mock-rfp");
  await page.getByLabel("현장 지역").selectOption("부산");
  await page
    .getByLabel("원문 발췌")
    .fill("차량 영상에서 대기시간을 집계하는 시스템을 개발한다.");
  await page.getByRole("button", { name: "원문 등록" }).click();
  await page.getByRole("link", { name: title }).click();
  const create = page.getByRole("button", { name: "검증안 생성" });
  await expect(
    page.getByRole("heading", { name: "사업 가설과 검증 실험" }),
  ).toBeVisible();
  if (await create.count()) await create.click();
  await expect(page.getByText("첫 인터뷰 질문")).toBeVisible();
  await page.getByLabel("개인 메모").fill("물류 담당자 인터뷰");
  await page.getByRole("button", { name: "관심 목록에 저장" }).click();
  await expect(page.getByRole("status")).toHaveText("저장했습니다");
  await page.getByRole("link", { name: "관심 목록", exact: true }).click();
  await page
    .getByRole("article")
    .filter({ hasText: title })
    .getByRole("checkbox")
    .check();
  await expect(page.getByRole("heading", { name: "후보 비교" })).toBeVisible();
  await expect(page.getByText(/물류 담당자 인터뷰/)).toBeVisible();
});
