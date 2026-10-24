import { PolicyDeny } from "../../../src/domain/policy/PolicyDeny.ts";

export const aPolicyDeny = (): PolicyDeny =>
  new PolicyDeny("/src/secret.ts", "blocked by policy");

export const aPolicyDenyWithParams = ({
  path = "/src/secret.ts",
  reason = "blocked by policy",
}: {
  path?: string;
  reason?: string;
} = {}): PolicyDeny => new PolicyDeny(path, reason);