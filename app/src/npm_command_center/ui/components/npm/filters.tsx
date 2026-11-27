import { createContext, useContext, useState, type ReactNode } from "react";

export const REGIONS = ["East", "Central", "West", "Canada"] as const;

type Filters = {
  region: string | null;
  setRegion: (r: string | null) => void;
  sellerId: string | null;
  setSellerId: (s: string | null) => void;
};
const Ctx = createContext<Filters | null>(null);

export function FiltersProvider({ children }: { children: ReactNode }) {
  const [region, setRegion] = useState<string | null>(null);
  const [sellerId, setSellerId] = useState<string | null>(null);
  return <Ctx.Provider value={{ region, setRegion, sellerId, setSellerId }}>{children}</Ctx.Provider>;
}

export function useFilters() {
  const c = useContext(Ctx);
  if (!c) throw new Error("FiltersProvider missing");
  return c;
}
