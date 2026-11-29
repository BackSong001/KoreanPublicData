import Desk from "../desk";
export default async function Page({
  params,
}: {
  params: Promise<{ path?: string[] }>;
}) {
  return <Desk path={(await params).path || []} />;
}
