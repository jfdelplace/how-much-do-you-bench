---
- Before changing anything, run `terraform plan` (if init works) to see drift: resources changed outside Terraform must not be silently reverted by your change.
name: terraform
description: Use for Terraform / HCL / AWS infrastructure - load balancers, security groups, networking, renaming or re-keying resources, state.
---
- Before changing anything, run `terraform plan` (if init works) to see drift: resources changed outside Terraform must not be silently reverted by your change.
- Read all .tf files first. Reference resources (`aws_security_group.x.id`), no hardcoded IDs/CIDRs. Security-group to security-group rules use `source_security_group_id`/`referenced_security_group_id`, not cidr_blocks.
- ALB: internet-facing, public subnets (>=2 AZs), listener -> target group (port, protocol, health check path) -> attachment to the instance.
- Run `terraform fmt` and `terraform validate` (init with `-backend=false` if needed) when available.
- Renaming resources, changing `count` to `for_each`, or new map keys: add `moved { from = a.b[0] to = a.b["key"] }` blocks (or `terraform state mv`) so nothing is destroyed and recreated. `terraform plan` must show 0 to destroy for things that only moved.
- Keep variable/outputs interfaces stable; grep every reference (`grep -rn 'aws_x.y' *.tf`) after a rename.
