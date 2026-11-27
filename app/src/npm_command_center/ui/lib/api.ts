import { useQuery, useSuspenseQuery, useMutation } from "@tanstack/react-query";
import type { UseQueryOptions, UseSuspenseQueryOptions, UseMutationOptions } from "@tanstack/react-query";
export class ApiError extends Error {
    status: number;
    statusText: string;
    body: unknown;
    constructor(status: number, statusText: string, body: unknown){
        super(`HTTP ${status}: ${statusText}`);
        this.name = "ApiError";
        this.status = status;
        this.statusText = statusText;
        this.body = body;
    }
}
export interface BreakdownRow {
    committed: number;
    dimension: string;
    forecast_realization: number;
    high_risk_campaigns: number;
    leakage_forecast: number;
    revenue_at_risk_open: number;
}
export interface CampaignDetailOut {
    actions: SellerActionOut[];
    item: QueueItem;
}
export interface DraftOut {
    campaign_id: string;
    email_body: string;
    email_subject: string;
    model: string;
    plan: string;
}
export interface FunnelOut {
    fiscal_year: string;
    measurement_path: string | null;
    stages: FunnelStage[];
}
export interface FunnelStage {
    advanced: number;
    budget_lost: number;
    conversion_rate: number | null;
    entries: number;
    lost: number;
    median_days: number | null;
    stage: string;
    stage_order: number;
}
export interface GenieAnswerOut {
    columns?: string[];
    conversation_id: string;
    identity: string;
    message_id: string;
    rows?: unknown[][];
    sql?: string | null;
    sql_description?: string | null;
    status: string;
    suggested_questions?: string[];
    text?: string | null;
}
export interface GenieAskIn {
    conversation_id?: string | null;
    question: string;
}
export interface HTTPValidationError {
    detail?: ValidationError[];
}
export interface JbpRow {
    advertiser_name: string;
    category: string;
    committed_amount: number;
    delivered_spend: number;
    forecast_realization: number;
    high_risk_campaigns: number;
    jbp_id: string;
    jbp_name: string;
    leakage_forecast: number;
    revenue_at_risk_open: number;
    sales_region: string;
    seller_name: string;
}
export interface KpiOut {
    as_of: string | null;
    commitment_elapsed_pct: number;
    committed: number;
    delivered: number;
    fiscal_year: string;
    forecast_delivered: number;
    forecast_realization: number;
    high_risk_campaigns: number;
    jbps: number;
    leakage_forecast: number;
    open_campaigns: number;
    prior_year_realization: number | null;
    realization_to_date: number;
    region: string | null;
    revenue_at_risk_open: number;
    unplanned_commitment: number;
}
export interface MeOut {
    all_regions?: boolean;
    display_name: string | null;
    email: string | null;
    persona: "leadership" | "seller";
    regions?: string[];
    seller?: SellerOut | null;
}
export interface QueueItem {
    activities_14d: number | null;
    ad_product: string;
    advertiser_name: string;
    advertiser_tier: string;
    ai_blocker: string | null;
    campaign_id: string;
    campaign_name: string;
    category: string;
    days_in_current_stage: number | null;
    days_since_last_activity: number | null;
    driver_1: string | null;
    driver_2: string | null;
    driver_3: string | null;
    flight_end: string | null;
    flight_start: string | null;
    jbp_name: string;
    last_action?: string | null;
    last_action_at?: string | null;
    latest_note_sentiment: string | null;
    latest_note_summary: string | null;
    measurement_path: string;
    p_advance: number | null;
    planned_budget: number;
    primary_competitor: string;
    protective_factor: string | null;
    recommended_action: string | null;
    revenue_at_risk: number;
    risk_score: number | null;
    risk_tier: string | null;
    sales_region: string;
    seller_health: string | null;
    seller_id: string;
    seller_name: string;
    seller_priority_rank: number;
    seller_tagged_blocker: string | null;
    stage: string;
}
export interface QueueOut {
    high_risk: number;
    items: QueueItem[];
    scope: string;
    total_open: number;
    total_revenue_at_risk: number;
}
export interface RealizationPoint {
    committed: number;
    delivered: number;
    fiscal_year: string;
    forecast_delivered: number;
    forecast_realization: number;
    is_forecast: boolean;
    realization: number;
}
export interface SellerActionIn {
    action_type: "acknowledged" | "next_step_logged" | "escalated" | "dismissed";
    ai_draft_used?: boolean;
    note?: string | null;
}
export interface SellerActionOut {
    action_id: string;
    action_type: string;
    actor_email: string | null;
    advertiser_name: string | null;
    ai_draft_used: boolean;
    campaign_id: string;
    campaign_name: string | null;
    created_at: string;
    note: string | null;
    revenue_at_risk_at_action: number | null;
    risk_score_at_action: number | null;
}
export interface SellerOut {
    manager_name: string | null;
    sales_region: string;
    seller_email: string;
    seller_id: string;
    seller_name: string;
    seller_title: string | null;
}
export interface ValidationError {
    ctx?: Record<string, unknown>;
    input?: unknown;
    loc: (string | number)[];
    msg: string;
    type: string;
}
export interface VersionOut {
    version: string;
}
export interface RecentActionsParams {
    limit?: number;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const recentActions = async (params?: RecentActionsParams, options?: RequestInit): Promise<{
    data: SellerActionOut[];
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.limit != null) searchParams.set("limit", String(params?.limit));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/actions/recent?${queryString}` : "/api/actions/recent";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const recentActionsKey = (params?: RecentActionsParams)=>{
    return [
        "/api/actions/recent",
        params
    ] as const;
};
export function useRecentActions<TData = {
    data: SellerActionOut[];
}>(options?: {
    params?: RecentActionsParams;
    query?: Omit<UseQueryOptions<{
        data: SellerActionOut[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: recentActionsKey(options?.params),
        queryFn: ()=>recentActions(options?.params),
        ...options?.query
    });
}
export function useRecentActionsSuspense<TData = {
    data: SellerActionOut[];
}>(options?: {
    params?: RecentActionsParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: SellerActionOut[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: recentActionsKey(options?.params),
        queryFn: ()=>recentActions(options?.params),
        ...options?.query
    });
}
export interface GetCampaignParams {
    campaign_id: string;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const getCampaign = async (params: GetCampaignParams, options?: RequestInit): Promise<{
    data: CampaignDetailOut;
}> =>{
    const res = await fetch(`/api/campaigns/${params.campaign_id}`, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const getCampaignKey = (params?: GetCampaignParams)=>{
    return [
        "/api/campaigns/{campaign_id}",
        params
    ] as const;
};
export function useGetCampaign<TData = {
    data: CampaignDetailOut;
}>(options: {
    params: GetCampaignParams;
    query?: Omit<UseQueryOptions<{
        data: CampaignDetailOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: getCampaignKey(options.params),
        queryFn: ()=>getCampaign(options.params),
        ...options?.query
    });
}
export function useGetCampaignSuspense<TData = {
    data: CampaignDetailOut;
}>(options: {
    params: GetCampaignParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: CampaignDetailOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: getCampaignKey(options.params),
        queryFn: ()=>getCampaign(options.params),
        ...options?.query
    });
}
export interface LogActionParams {
    campaign_id: string;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const logAction = async (params: LogActionParams, data: SellerActionIn, options?: RequestInit): Promise<{
    data: SellerActionOut;
}> =>{
    const res = await fetch(`/api/campaigns/${params.campaign_id}/actions`, {
        ...options,
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        },
        body: JSON.stringify(data)
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export function useLogAction(options?: {
    mutation?: UseMutationOptions<{
        data: SellerActionOut;
    }, ApiError, {
        params: LogActionParams;
        data: SellerActionIn;
    }>;
}) {
    return useMutation({
        mutationFn: (vars)=>logAction(vars.params, vars.data),
        ...options?.mutation
    });
}
export interface DraftNextStepParams {
    campaign_id: string;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const draftNextStep = async (params: DraftNextStepParams, options?: RequestInit): Promise<{
    data: DraftOut;
}> =>{
    const res = await fetch(`/api/campaigns/${params.campaign_id}/draft`, {
        ...options,
        method: "POST",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export function useDraftNextStep(options?: {
    mutation?: UseMutationOptions<{
        data: DraftOut;
    }, ApiError, {
        params: DraftNextStepParams;
    }>;
}) {
    return useMutation({
        mutationFn: (vars)=>draftNextStep(vars.params),
        ...options?.mutation
    });
}
export interface ExecBreakdownParams {
    by?: string;
    fiscal_year?: string;
    region?: string | null;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const execBreakdown = async (params?: ExecBreakdownParams, options?: RequestInit): Promise<{
    data: BreakdownRow[];
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.by != null) searchParams.set("by", String(params?.by));
    if (params?.fiscal_year != null) searchParams.set("fiscal_year", String(params?.fiscal_year));
    if (params?.region != null) searchParams.set("region", String(params?.region));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/exec/breakdown?${queryString}` : "/api/exec/breakdown";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const execBreakdownKey = (params?: ExecBreakdownParams)=>{
    return [
        "/api/exec/breakdown",
        params
    ] as const;
};
export function useExecBreakdown<TData = {
    data: BreakdownRow[];
}>(options?: {
    params?: ExecBreakdownParams;
    query?: Omit<UseQueryOptions<{
        data: BreakdownRow[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: execBreakdownKey(options?.params),
        queryFn: ()=>execBreakdown(options?.params),
        ...options?.query
    });
}
export function useExecBreakdownSuspense<TData = {
    data: BreakdownRow[];
}>(options?: {
    params?: ExecBreakdownParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: BreakdownRow[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: execBreakdownKey(options?.params),
        queryFn: ()=>execBreakdown(options?.params),
        ...options?.query
    });
}
export interface ExecFunnelParams {
    fiscal_year?: string;
    region?: string | null;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const execFunnel = async (params?: ExecFunnelParams, options?: RequestInit): Promise<{
    data: FunnelOut[];
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.fiscal_year != null) searchParams.set("fiscal_year", String(params?.fiscal_year));
    if (params?.region != null) searchParams.set("region", String(params?.region));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/exec/funnel?${queryString}` : "/api/exec/funnel";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const execFunnelKey = (params?: ExecFunnelParams)=>{
    return [
        "/api/exec/funnel",
        params
    ] as const;
};
export function useExecFunnel<TData = {
    data: FunnelOut[];
}>(options?: {
    params?: ExecFunnelParams;
    query?: Omit<UseQueryOptions<{
        data: FunnelOut[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: execFunnelKey(options?.params),
        queryFn: ()=>execFunnel(options?.params),
        ...options?.query
    });
}
export function useExecFunnelSuspense<TData = {
    data: FunnelOut[];
}>(options?: {
    params?: ExecFunnelParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: FunnelOut[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: execFunnelKey(options?.params),
        queryFn: ()=>execFunnel(options?.params),
        ...options?.query
    });
}
export interface ExecKpisParams {
    fiscal_year?: string;
    region?: string | null;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const execKpis = async (params?: ExecKpisParams, options?: RequestInit): Promise<{
    data: KpiOut;
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.fiscal_year != null) searchParams.set("fiscal_year", String(params?.fiscal_year));
    if (params?.region != null) searchParams.set("region", String(params?.region));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/exec/kpis?${queryString}` : "/api/exec/kpis";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const execKpisKey = (params?: ExecKpisParams)=>{
    return [
        "/api/exec/kpis",
        params
    ] as const;
};
export function useExecKpis<TData = {
    data: KpiOut;
}>(options?: {
    params?: ExecKpisParams;
    query?: Omit<UseQueryOptions<{
        data: KpiOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: execKpisKey(options?.params),
        queryFn: ()=>execKpis(options?.params),
        ...options?.query
    });
}
export function useExecKpisSuspense<TData = {
    data: KpiOut;
}>(options?: {
    params?: ExecKpisParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: KpiOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: execKpisKey(options?.params),
        queryFn: ()=>execKpis(options?.params),
        ...options?.query
    });
}
export interface ExecRealizationTrendParams {
    region?: string | null;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const execRealizationTrend = async (params?: ExecRealizationTrendParams, options?: RequestInit): Promise<{
    data: RealizationPoint[];
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.region != null) searchParams.set("region", String(params?.region));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/exec/realization-trend?${queryString}` : "/api/exec/realization-trend";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const execRealizationTrendKey = (params?: ExecRealizationTrendParams)=>{
    return [
        "/api/exec/realization-trend",
        params
    ] as const;
};
export function useExecRealizationTrend<TData = {
    data: RealizationPoint[];
}>(options?: {
    params?: ExecRealizationTrendParams;
    query?: Omit<UseQueryOptions<{
        data: RealizationPoint[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: execRealizationTrendKey(options?.params),
        queryFn: ()=>execRealizationTrend(options?.params),
        ...options?.query
    });
}
export function useExecRealizationTrendSuspense<TData = {
    data: RealizationPoint[];
}>(options?: {
    params?: ExecRealizationTrendParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: RealizationPoint[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: execRealizationTrendKey(options?.params),
        queryFn: ()=>execRealizationTrend(options?.params),
        ...options?.query
    });
}
export interface ExecTopJbpsParams {
    fiscal_year?: string;
    region?: string | null;
    limit?: number;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const execTopJbps = async (params?: ExecTopJbpsParams, options?: RequestInit): Promise<{
    data: JbpRow[];
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.fiscal_year != null) searchParams.set("fiscal_year", String(params?.fiscal_year));
    if (params?.region != null) searchParams.set("region", String(params?.region));
    if (params?.limit != null) searchParams.set("limit", String(params?.limit));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/exec/top-jbps?${queryString}` : "/api/exec/top-jbps";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const execTopJbpsKey = (params?: ExecTopJbpsParams)=>{
    return [
        "/api/exec/top-jbps",
        params
    ] as const;
};
export function useExecTopJbps<TData = {
    data: JbpRow[];
}>(options?: {
    params?: ExecTopJbpsParams;
    query?: Omit<UseQueryOptions<{
        data: JbpRow[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: execTopJbpsKey(options?.params),
        queryFn: ()=>execTopJbps(options?.params),
        ...options?.query
    });
}
export function useExecTopJbpsSuspense<TData = {
    data: JbpRow[];
}>(options?: {
    params?: ExecTopJbpsParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: JbpRow[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: execTopJbpsKey(options?.params),
        queryFn: ()=>execTopJbps(options?.params),
        ...options?.query
    });
}
export interface AskGenieParams {
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const askGenie = async (data: GenieAskIn, params?: AskGenieParams, options?: RequestInit): Promise<{
    data: GenieAnswerOut;
}> =>{
    const res = await fetch("/api/genie/ask", {
        ...options,
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        },
        body: JSON.stringify(data)
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export function useAskGenie(options?: {
    mutation?: UseMutationOptions<{
        data: GenieAnswerOut;
    }, ApiError, {
        params: AskGenieParams;
        data: GenieAskIn;
    }>;
}) {
    return useMutation({
        mutationFn: (vars)=>askGenie(vars.data, vars.params),
        ...options?.mutation
    });
}
export interface MeParams {
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const me = async (params?: MeParams, options?: RequestInit): Promise<{
    data: MeOut;
}> =>{
    const res = await fetch("/api/me", {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const meKey = (params?: MeParams)=>{
    return [
        "/api/me",
        params
    ] as const;
};
export function useMe<TData = {
    data: MeOut;
}>(options?: {
    params?: MeParams;
    query?: Omit<UseQueryOptions<{
        data: MeOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: meKey(options?.params),
        queryFn: ()=>me(options?.params),
        ...options?.query
    });
}
export function useMeSuspense<TData = {
    data: MeOut;
}>(options?: {
    params?: MeParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: MeOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: meKey(options?.params),
        queryFn: ()=>me(options?.params),
        ...options?.query
    });
}
export interface WorkQueueParams {
    seller_id?: string | null;
    region?: string | null;
    risk_tier?: string | null;
    limit?: number;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const workQueue = async (params?: WorkQueueParams, options?: RequestInit): Promise<{
    data: QueueOut;
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.seller_id != null) searchParams.set("seller_id", String(params?.seller_id));
    if (params?.region != null) searchParams.set("region", String(params?.region));
    if (params?.risk_tier != null) searchParams.set("risk_tier", String(params?.risk_tier));
    if (params?.limit != null) searchParams.set("limit", String(params?.limit));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/queue?${queryString}` : "/api/queue";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const workQueueKey = (params?: WorkQueueParams)=>{
    return [
        "/api/queue",
        params
    ] as const;
};
export function useWorkQueue<TData = {
    data: QueueOut;
}>(options?: {
    params?: WorkQueueParams;
    query?: Omit<UseQueryOptions<{
        data: QueueOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: workQueueKey(options?.params),
        queryFn: ()=>workQueue(options?.params),
        ...options?.query
    });
}
export function useWorkQueueSuspense<TData = {
    data: QueueOut;
}>(options?: {
    params?: WorkQueueParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: QueueOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: workQueueKey(options?.params),
        queryFn: ()=>workQueue(options?.params),
        ...options?.query
    });
}
export interface ListSellersParams {
    region?: string | null;
    "X-Forwarded-Host"?: string | null;
    "X-Forwarded-Preferred-Username"?: string | null;
    "X-Forwarded-User"?: string | null;
    "X-Forwarded-Email"?: string | null;
    "X-Request-Id"?: string | null;
    "X-Forwarded-Access-Token"?: string | null;
}
export const listSellers = async (params?: ListSellersParams, options?: RequestInit): Promise<{
    data: SellerOut[];
}> =>{
    const searchParams = new URLSearchParams();
    if (params?.region != null) searchParams.set("region", String(params?.region));
    const queryString = searchParams.toString();
    const url = queryString ? `/api/sellers?${queryString}` : "/api/sellers";
    const res = await fetch(url, {
        ...options,
        method: "GET",
        headers: {
            ...(params?.["X-Forwarded-Host"] != null && {
                "X-Forwarded-Host": params["X-Forwarded-Host"]
            }),
            ...(params?.["X-Forwarded-Preferred-Username"] != null && {
                "X-Forwarded-Preferred-Username": params["X-Forwarded-Preferred-Username"]
            }),
            ...(params?.["X-Forwarded-User"] != null && {
                "X-Forwarded-User": params["X-Forwarded-User"]
            }),
            ...(params?.["X-Forwarded-Email"] != null && {
                "X-Forwarded-Email": params["X-Forwarded-Email"]
            }),
            ...(params?.["X-Request-Id"] != null && {
                "X-Request-Id": params["X-Request-Id"]
            }),
            ...(params?.["X-Forwarded-Access-Token"] != null && {
                "X-Forwarded-Access-Token": params["X-Forwarded-Access-Token"]
            }),
            ...options?.headers
        }
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const listSellersKey = (params?: ListSellersParams)=>{
    return [
        "/api/sellers",
        params
    ] as const;
};
export function useListSellers<TData = {
    data: SellerOut[];
}>(options?: {
    params?: ListSellersParams;
    query?: Omit<UseQueryOptions<{
        data: SellerOut[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: listSellersKey(options?.params),
        queryFn: ()=>listSellers(options?.params),
        ...options?.query
    });
}
export function useListSellersSuspense<TData = {
    data: SellerOut[];
}>(options?: {
    params?: ListSellersParams;
    query?: Omit<UseSuspenseQueryOptions<{
        data: SellerOut[];
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: listSellersKey(options?.params),
        queryFn: ()=>listSellers(options?.params),
        ...options?.query
    });
}
export const version = async (options?: RequestInit): Promise<{
    data: VersionOut;
}> =>{
    const res = await fetch("/api/version", {
        ...options,
        method: "GET"
    });
    if (!res.ok) {
        const body = await res.text();
        let parsed: unknown;
        try {
            parsed = JSON.parse(body);
        } catch  {
            parsed = body;
        }
        throw new ApiError(res.status, res.statusText, parsed);
    }
    return {
        data: await res.json()
    };
};
export const versionKey = ()=>{
    return [
        "/api/version"
    ] as const;
};
export function useVersion<TData = {
    data: VersionOut;
}>(options?: {
    query?: Omit<UseQueryOptions<{
        data: VersionOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useQuery({
        queryKey: versionKey(),
        queryFn: ()=>version(),
        ...options?.query
    });
}
export function useVersionSuspense<TData = {
    data: VersionOut;
}>(options?: {
    query?: Omit<UseSuspenseQueryOptions<{
        data: VersionOut;
    }, ApiError, TData>, "queryKey" | "queryFn">;
}) {
    return useSuspenseQuery({
        queryKey: versionKey(),
        queryFn: ()=>version(),
        ...options?.query
    });
}
