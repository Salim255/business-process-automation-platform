"""Development-only bootstrap. Credentials are read interactively, never from CLI arguments."""

import argparse
import getpass

from sqlalchemy import select

from app.core.errors import require
from app.infrastructure.database.models import (
    AuditEvent,
    Member,
    MemberRole,
    Organization,
    Permission,
    Role,
    RolePermission,
    User,
    UserProfile,
)
from app.infrastructure.database.session import SessionLocal, settings
from app.modules.authentication.service import password_hash
from app.modules.organizations.service import ROLE_PERMISSIONS


def bootstrap(db, organization, email, name, password):
    require(not db.scalar(select(User).where(User.email == email.lower())), "User already exists")
    for key, (label, permissions) in ROLE_PERMISSIONS.items():
        if not db.get(Role, key):
            db.add(Role(name=key, label=label))
        for permission in permissions:
            if not db.get(Permission, permission):
                db.add(Permission(name=permission))
                db.flush()
            if not db.get(RolePermission, (key, permission)):
                db.add(RolePermission(role_name=key, permission_name=permission))
    org = Organization(name=organization)
    user = User(email=email.lower(), name=name, password_hash=password_hash(password))
    db.add_all([org, user])
    db.flush()
    db.add(UserProfile(user_id=user.id))
    member = Member(organization_id=org.id, user_id=user.id)
    db.add(member)
    db.flush()
    db.add(MemberRole(member_id=member.id, role_name="administrator"))
    db.add(
        AuditEvent(
            organization_id=org.id,
            actor_id=user.id,
            event_type="organization.bootstrapped",
            entity_id=org.id,
        )
    )
    db.flush()
    return org, user


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    require(settings.app_env == "development", "Bootstrap is development-only")
    organization = input("Organization: ").strip()
    email = input("Administrator email: ").strip()
    name = input("Administrator name: ").strip()
    password = getpass.getpass("Password (12+ characters): ")
    require(
        bool(organization and name and "@" in email), "Supply valid organization, email and name"
    )
    with SessionLocal.begin() as db:
        bootstrap(db, organization, email, name, password)
    print("Organization and administrator created.")


if __name__ == "__main__":
    main()
