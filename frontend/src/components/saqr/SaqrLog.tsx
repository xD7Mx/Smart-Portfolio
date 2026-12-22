/* ══ سجلُّ صقر ══ — ما فعله بوقته، سطراً سطراً (كان داخل ‏SaqrDesk؛ وفي ‏D1104 تقرؤه اللوحتان) */
import { ArrowDownRight, ArrowUpRight, BellRing, Hand, Info, ShieldAlert } from "lucide-react";
import { dday, hhmm, type SLog } from "./saqr";

const Num = ({ v, className }: { v: string; className?: string }) => <bdi dir="ltr" className={"tabular-nums " + (className || "")}>{v}</bdi>;
const KIND: Record<string, [any, string]> = { buy: [ArrowUpRight, "pos"], sell: [ArrowDownRight, "neg"], alert: [BellRing, "warn"], manual: [Hand, "info"], info: [Info, ""], error: [ShieldAlert, "neg"] };

export default function SaqrLog({ log }: { log: SLog[] }) {
  return (
    <ul className="sq-logl">
      {log.map((l, i) => {
        const [I, c] = KIND[l.kind] || KIND.info;
        return (
          <li key={l.at + i} data-role="sq-log-row" data-kind={l.kind}>
            <span className={"sq-li " + c}><I size={13} /></span>
            <Num v={`${dday(l.at)} ${hhmm(l.at)}`} className="sq-muted" />
            <span>{l.text}</span>
          </li>
        );
      })}
    </ul>
  );
}
