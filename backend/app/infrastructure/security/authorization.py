from sqlalchemy import select

from app.infrastructure.database.models import Member, MemberRole, RolePermission
from app.modules.authorization.authz_shared.types import Membership


class SqlAuthorizationRepository:
    def __init__(self, db):
        self.db = db

    def membership(self, user_id, organization_id):
        member = self.db.scalar(
            select(Member).where(
                Member.user_id == user_id, Member.organization_id == organization_id
            )
        )
        return Membership(member.id, member.organization_id, member.user_id) if member else None

    def permissions(self, member_id):
        return frozenset(
            self.db.scalars(
                select(RolePermission.permission_name)
                .join(MemberRole, MemberRole.role_name == RolePermission.role_name)
                .where(MemberRole.member_id == member_id)
            )
        )
