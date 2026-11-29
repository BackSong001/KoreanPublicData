import { NextResponse, type NextRequest } from "next/server";

export function proxy(request: NextRequest) {
  const host = request.headers.get("host") || "";
  const origin = request.headers.get("origin");
  if (!/^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(host) ||
      (origin && origin !== "http://" + host)) {
    return new NextResponse("Local access only", {status:403});
  }
  return NextResponse.next();
}
export const config = {matcher:"/api/:path*"};
