"""
Account-level identity for NorthPeak Media+ (idempotent, additive only).

Creates account groups + service principals, assigns them to the FE workspace, and adds the builder to the
leadership + data engineering groups. Output is logged as evidence.

    python scripts/setup_identity.py --account-profile febar-acnt --workspace-id 7474650286343990
"""
import argparse
import json

from databricks.sdk import AccountClient
from databricks.sdk.service import iam

PREFIX = "cedip_npm_"
GROUPS = {
    "media_leadership": "NorthPeak Media+ sales leadership. Sees all regions.",
    "sellers_east": "Account Directors, East region",
    "sellers_central": "Account Directors, Central region",
    "sellers_west": "Account Directors, West region",
    "sellers_canada": "Account Directors, Canada region",
    "data_engineering": "Owns the ad sales lakehouse (pipelines, models, serving).",
}
SERVICE_PRINCIPALS = {
    "cedip-npm-pipeline-sp": ["data_engineering"],      # run-as for the production job
    "cedip-npm-seller-east-sp": ["sellers_east"],       # test principal proving row-level security
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--account-profile", default="febar-acnt")
    ap.add_argument("--workspace-id", type=int, default=7474650286343990)
    ap.add_argument("--builder", default="carlos.dip@databricks.com")
    args = ap.parse_args()
    a = AccountClient(profile=args.account_profile)
    log = {"groups": {}, "service_principals": {}, "workspace_assignments": []}

    gids = {}
    for g, desc in GROUPS.items():
        name = PREFIX + g
        existing = list(a.groups.list(filter=f'displayName eq "{name}"'))
        grp = existing[0] if existing else a.groups.create(display_name=name)
        gids[g] = grp.id
        log["groups"][name] = {"id": grp.id, "created": not existing, "purpose": desc}

    def add_member(group_key, member_id):
        a.groups.patch(id=gids[group_key], schemas=[iam.PatchSchema.URN_IETF_PARAMS_SCIM_API_MESSAGES_2_0_PATCH_OP],
                       operations=[iam.Patch(op=iam.PatchOp.ADD, value={"members": [{"value": member_id}]})])

    for sp_name, groups in SERVICE_PRINCIPALS.items():
        existing = list(a.service_principals.list(filter=f'displayName eq "{sp_name}"'))
        sp = existing[0] if existing else a.service_principals.create(display_name=sp_name, active=True)
        for g in groups:
            add_member(g, sp.id)
        log["service_principals"][sp_name] = {"id": sp.id, "application_id": sp.application_id,
                                              "created": not existing, "groups": [PREFIX + g for g in groups]}

    me = list(a.users.list(filter=f'userName eq "{args.builder}"'))[0]
    for g in ("media_leadership", "data_engineering"):
        add_member(g, me.id)

    for g, gid in gids.items():
        a.workspace_assignment.update(workspace_id=args.workspace_id, principal_id=int(gid),
                                      permissions=[iam.WorkspacePermission.USER])
        log["workspace_assignments"].append({"principal": PREFIX + g, "permissions": ["USER"]})
    for sp_name, meta in log["service_principals"].items():
        a.workspace_assignment.update(workspace_id=args.workspace_id, principal_id=int(meta["id"]),
                                      permissions=[iam.WorkspacePermission.USER])
        log["workspace_assignments"].append({"principal": sp_name, "permissions": ["USER"]})

    print(json.dumps(log, indent=2))


if __name__ == "__main__":
    main()
