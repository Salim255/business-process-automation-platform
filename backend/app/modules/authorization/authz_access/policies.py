from uuid import UUID


def may_read_request(
    *,
    actor_organization: UUID,
    resource_organization: UUID,
    owner: bool,
    assignee: bool,
    department_manager: bool,
    organization_reader: bool,
) -> bool:
    return actor_organization == resource_organization and (
        owner or assignee or department_manager or organization_reader
    )
