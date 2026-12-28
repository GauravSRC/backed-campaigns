import { runtime as load } from "../lib/bundle";
import Desk from "../components/Desk";
export const dynamic = "force-dynamic";
export default function Page() {
  return <Desk b={load()} />;
}
