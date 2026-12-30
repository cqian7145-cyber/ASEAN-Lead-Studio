import { QueryClient, useQuery } from "@tanstack/react-query";
export type Space = { name: string; role: string; id: string };
export type Session = { spaces: Space[]; tenant_id: string; token: string };
export type Me = Space & {
  plan: string;
  brand: string;
  logo: string;
  ai: number;
  enrich: number;
  search: number;
  offline: boolean;
  checkout: boolean;
  features: Record<string, boolean>;
  plans: Record<
    string,
    {
      monthly: number;
      seats: number;
      search: number;
      enrich: number;
      ai: number;
    }
  >;
};
export type Pack = {
  currency: string;
  channel: string;
  route: string;
  zones: string[];
  modes: string[];
  template: string;
  payment: string;
  tax: number | null;
  compliance: string;
};
export type Person = {
  id: string;
  name: string;
  role: string;
  phone: string;
  whatsapp_e164: string;
  wa_link: string;
  email: string;
  verify_status: string;
};
export type Company = {
  id: string;
  name: string;
  stage: string;
  country_code: string;
  shipping_zone: string;
  city: string;
  industry: string;
  type: string;
  website: string;
  signal: string;
  eventDate: string;
  fact: string;
  star: boolean;
  revision: number;
  verified: boolean;
  tags: string;
  uen_or_ssm: string;
  stores: number;
  due: string;
  contacts: Person[];
  snapshots: { url: string; body: string }[];
  events: { text: string }[];
};
export type Sku = {
  id: string;
  name: string;
  material: string;
  moq: number;
  weight_kg: number;
  length: number;
  width: number;
  height: number;
  carton: number;
  unit_cost?: number;
  market: number;
  floor_price?: number;
  health?: string;
  tiers?: { qty: number; unit_cost: number }[];
  [k: string]: unknown;
};
export type Quote = {
  id: string;
  company_id: string;
  number: string;
  date: string;
  currency: string;
  total: number;
  buyer: string;
  share_token: string;
  seconds: number;
  status: string;
  health: string;
};
export type Message = {
  id: string;
  company_id: string;
  step: number;
  draft: string;
  due: number;
  channel: string;
  email: string;
  phone: string;
  wa_url: string;
  status: string;
  verify_status: string;
  opened: number;
};
export type Data = {
  me: Me;
  companies: Company[];
  skus: Sku[];
  quotes: Quote[];
  messages: Message[];
  packs: Record<string, Pack>;
  country: string;
  setCountry: (s: string) => void;
  go: (s: string) => void;
  open: (s: string) => void;
};
export const stages = [
  "待开发",
  "已联系",
  "已回复",
  "已询价",
  "已报价",
  "已成交",
  "已拒绝",
];
export const markets: Record<string, string> = {
  SG: "新加坡",
  MY: "马来西亚",
  VN: "越南",
  TH: "泰国",
  ID: "印度尼西亚",
  PH: "菲律宾",
  HK: "香港",
};
export const money = (v: number | string) =>
  Number(v).toLocaleString("zh-CN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
export const client = new QueryClient({
  defaultOptions: {
    queries: { retry: false, refetchOnWindowFocus: false, staleTime: 15000 },
  },
});
export function session(): Session | null {
  return JSON.parse(sessionStorage.getItem("studio") || "null");
}
export function login(data?: Session) {
  client.clear();
  if (data) sessionStorage.setItem("studio", JSON.stringify(data));
  else sessionStorage.removeItem("studio");
  location.reload();
}
export function notice(text: string) {
  window.dispatchEvent(new CustomEvent("toast", { detail: text }));
}
export async function api<T = unknown>(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
): Promise<T> {
  const res = await fetch("/api/v1/" + path, {
    method,
    headers: {
      Authorization: "Bearer " + (session()?.token || ""),
      ...(body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
    },
    body:
      body === undefined
        ? undefined
        : body instanceof FormData
          ? body
          : JSON.stringify(body),
  });
  const data = await res
    .json()
    .catch(() => ({ detail: "服务异常，请检查配置" }));
  if (!res.ok) {
    if (res.status === 401 && session()) login();
    throw new Error(data.detail || res.statusText);
  }
  return data;
}
export function useApi<T>(key: string, refresh?: number) {
  return useQuery({
    queryKey: [key],
    queryFn: () => api<T>(key),
    enabled: !!key,
    refetchInterval: refresh,
  });
}
export async function act<T = unknown>(
  key: string,
  body: unknown = {},
  method = "POST",
  done?: (r: T) => void,
) {
  try {
    const r = await api<T>(key, body, method);
    done?.(r);
    await client.invalidateQueries();
    if (!done) notice("操作已完成");
  } catch (e) {
    notice((e as Error).message);
    await client.invalidateQueries();
  }
}
export function form(el: HTMLFormElement) {
  return Object.fromEntries(new FormData(el).entries()) as Record<
    string,
    string
  >;
}
export const date = (time: number) =>
  new Date(time * 1000).toLocaleString("zh-CN", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
export function change(c: Company, patch: Partial<Company>) {
  return act("companies/" + c.id, { revision: c.revision, ...patch }, "PATCH");
}
