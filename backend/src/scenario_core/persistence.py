"""
Persistence layer for Scenario analytical state.

Provides save/load/query operations for ProjectModelState and ScenarioState,
using SQLAlchemy ORM with SQLite (development) or PostgreSQL (production).

Design principles:
- Immutable state snapshots: Each save creates a new version, doesn't overwrite
- Serialization: States are JSON-serialized to allow schema-free storage
- Auditability: Operation history is preserved for replay and debugging
- Separation: Persistence logic is independent of analytical operations
"""

from __future__ import annotations

import json
from dataclasses import fields, is_dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    inspect,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from .models import (
    ApprovalStatus,
    Assumption,
    AssumptionStatus,
    Bisociation,
    ChangeSignal,
    ClaimBasis,
    Consequence,
    CounterfactualCommand,
    Dependency,
    EvidenceKind,
    EvidenceSource,
    ExternalUpdate,
    FutureScenario,
    HistoricalEvent,
    InfluenceDirection,
    ProjectModelState,
    ResponseAction,
    RiskAssessment,
    RiskStatus,
    ScenarioKind,
    ScenarioState,
    TimeHorizon,
    UncertaintyType,
    Variable,
)
from .models import (
    OperationRecord as DomainOperationRecord,
)

# SQLAlchemy declarative base for ORM models
Base = declarative_base()


class ProjectModelRecord(Base):
    """ORM model for persisted ProjectModelState"""

    __tablename__ = "project_models"

    id = Column(String(255), primary_key=True)
    state_id = Column(String(255), unique=True, nullable=False, index=True)
    version = Column(Integer, nullable=False)
    project_id = Column(String(255), nullable=False, index=True)
    data = Column(Text, nullable=False)  # JSON-serialized ProjectModelState
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class ScenarioRecord(Base):
    """ORM model for persisted ScenarioState"""

    __tablename__ = "scenarios"

    id = Column(String(255), primary_key=True)
    scenario_id = Column(String(255), nullable=False, index=True)
    state_id = Column(String(255), unique=True, nullable=False, index=True)
    project_id = Column(String(255), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    data = Column(Text, nullable=False)  # JSON-serialized ScenarioState
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )


class OperationRecord(Base):
    """ORM model for operation history (supports replay)"""

    __tablename__ = "operations"

    id = Column(String(255), primary_key=True)
    scenario_id = Column(String(255), ForeignKey("scenarios.id"), nullable=False)
    operation_type = Column(String(255), nullable=False)
    # JSON-serialized operation parameters (e.g., {"assumption_id": "...", "new_status": "..."})
    operation_data = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)


class AuditLogRecord(Base):
    """ORM model for audit trail (who did what when)"""

    __tablename__ = "audit_log"

    id = Column(String(255), primary_key=True)
    entity_type = Column(String(255), nullable=False)  # "project" or "scenario"
    entity_id = Column(String(255), nullable=False, index=True)
    action = Column(String(255), nullable=False)  # "created", "modified", "branched"
    actor = Column(String(255), nullable=True)  # Optional user/system identifier
    details = Column(Text, nullable=True)  # JSON-serialized context
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)


class ScenarioRepository:
    """
    Repository for saving and loading Scenario analytical state.

    Handles:
    - Persistence of ProjectModelState and ScenarioState
    - Query operations (list, fetch by ID)
    - Operation history for replay
    - Audit trail for compliance
    """

    def __init__(self, database_url: str = "sqlite:///:memory:"):
        """
        Initialize repository with database connection.

        Args:
            database_url: SQLAlchemy connection string.
                         Examples:
                         - "sqlite:///scenario.db" (file-based)
                         - "sqlite:///:memory:" (in-memory, testing)
                         - "postgresql://user:pass@host/dbname" (PostgreSQL)
        """
        # Use StaticPool for in-memory SQLite (single connection)
        # Use default pool for file/network databases
        connect_args = {}
        poolclass = None
        if database_url.startswith("sqlite:///:memory:"):
            connect_args = {"check_same_thread": False}
            poolclass = StaticPool

        self.engine = create_engine(
            database_url,
            connect_args=connect_args,
            poolclass=poolclass,
        )
        self.Session = sessionmaker(bind=self.engine)
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        """Create all tables if they don't exist."""
        Base.metadata.create_all(self.engine)
        self._remove_legacy_scenario_uniqueness()

    def _remove_legacy_scenario_uniqueness(self) -> None:
        dialect = self.engine.dialect.name
        if dialect == "sqlite" and self._sqlite_has_unique_scenario_id():
            self._migrate_sqlite_scenarios()
            return
        inspector = inspect(self.engine)
        unique_constraints = inspector.get_unique_constraints("scenarios")
        scenario_uniques = [
            constraint
            for constraint in unique_constraints
            if constraint.get("column_names") == ["scenario_id"]
        ]
        unique_indexes = [
            index
            for index in inspector.get_indexes("scenarios")
            if index.get("unique") and index.get("column_names") == ["scenario_id"]
        ]
        if not scenario_uniques and not unique_indexes:
            return

        if dialect == "sqlite":
            self._migrate_sqlite_scenarios()
            return
        if dialect == "postgresql":
            with self.engine.begin() as connection:
                for constraint in scenario_uniques:
                    name = constraint["name"]
                    if name:
                        connection.exec_driver_sql(
                            f'ALTER TABLE scenarios DROP CONSTRAINT "{name}"'
                        )
                for index in unique_indexes:
                    name = index["name"]
                    if name:
                        connection.exec_driver_sql(f'DROP INDEX "{name}"')
            return
        raise RuntimeError(
            f"Legacy scenario uniqueness migration is required for {dialect!r}."
        )

    def _sqlite_has_unique_scenario_id(self) -> bool:
        with self.engine.connect() as connection:
            indexes = connection.exec_driver_sql(
                "PRAGMA index_list('scenarios')"
            ).fetchall()
            for index in indexes:
                if not index[2]:
                    continue
                columns = connection.exec_driver_sql(
                    f'PRAGMA index_info("{index[1]}")'
                ).fetchall()
                if [column[2] for column in columns] == ["scenario_id"]:
                    return True
        return False

    def _migrate_sqlite_scenarios(self) -> None:
        with self.engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()
            transaction = connection.begin()
            try:
                connection.exec_driver_sql(
                    """
                    CREATE TABLE scenarios_migrated (
                        id VARCHAR(255) NOT NULL PRIMARY KEY,
                        scenario_id VARCHAR(255) NOT NULL,
                        state_id VARCHAR(255) NOT NULL UNIQUE,
                        project_id VARCHAR(255) NOT NULL,
                        title VARCHAR(255) NOT NULL,
                        data TEXT NOT NULL,
                        created_at DATETIME NOT NULL,
                        updated_at DATETIME
                    )
                    """
                )
                connection.exec_driver_sql(
                    """
                    INSERT INTO scenarios_migrated (
                        id, scenario_id, state_id, project_id, title, data,
                        created_at, updated_at
                    )
                    SELECT
                        id, scenario_id, state_id, project_id, title, data,
                        created_at, updated_at
                    FROM scenarios
                    """
                )
                connection.exec_driver_sql("DROP TABLE scenarios")
                connection.exec_driver_sql(
                    "ALTER TABLE scenarios_migrated RENAME TO scenarios"
                )
                connection.exec_driver_sql(
                    "CREATE INDEX ix_scenarios_scenario_id "
                    "ON scenarios (scenario_id)"
                )
                connection.exec_driver_sql(
                    "CREATE INDEX ix_scenarios_state_id ON scenarios (state_id)"
                )
                connection.exec_driver_sql(
                    "CREATE INDEX ix_scenarios_project_id "
                    "ON scenarios (project_id)"
                )
                transaction.commit()
            except Exception:
                transaction.rollback()
                raise
            finally:
                connection.exec_driver_sql("PRAGMA foreign_keys=ON")

    def save_project_model(
        self, state: ProjectModelState, actor: str | None = None
    ) -> str:
        """
        Save a ProjectModelState to the database.

        Each save creates a new immutable record. Existing records are never
        overwritten.

        Args:
            state: The ProjectModelState to persist
            actor: Optional identifier for who triggered the save (for audit)

        Returns:
            The record ID (auto-generated UUID)

        Raises:
            ValueError: If state has invalid data
        """
        record_id = str(uuid4())

        session = self.Session()
        try:
            record = ProjectModelRecord(
                id=record_id,
                state_id=state.state_id,
                version=state.version,
                project_id=state.project_id,
                data=self._serialize(state),
            )
            session.add(record)

            # Audit log
            self._log_audit(
                session,
                entity_type="project",
                entity_id=state.project_id,
                action="saved",
                actor=actor,
                details={"state_id": state.state_id, "version": state.version},
            )

            session.commit()
            return record_id
        except (SQLAlchemyError, TypeError, ValueError) as error:
            session.rollback()
            raise ValueError(f"Failed to save project model: {error}") from error
        finally:
            session.close()

    def load_project_model(self, project_id: str) -> ProjectModelState | None:
        """
        Load the latest ProjectModelState for a project.

        Args:
            project_id: The project ID to load

        Returns:
            ProjectModelState if found, None otherwise
        """
        session = self.Session()
        try:
            record = (
                session.query(ProjectModelRecord)
                .filter_by(project_id=project_id)
                .order_by(
                    ProjectModelRecord.version.desc(),
                    ProjectModelRecord.created_at.desc(),
                )
                .first()
            )

            if record is None:
                return None

            return self._deserialize_project(record.data)
        finally:
            session.close()

    def load_project_model_by_state_id(
        self, state_id: str
    ) -> ProjectModelState | None:
        """Load a ProjectModelState by its state_id (for specific version)."""
        session = self.Session()
        try:
            record = session.query(ProjectModelRecord).filter_by(state_id=state_id).first()
            if record is None:
                return None
            return self._deserialize_project(record.data)
        finally:
            session.close()

    def list_project_states(self, project_id: str) -> list[ProjectModelState]:
        """List all saved states for a project (ordered by date)."""
        session = self.Session()
        try:
            records = (
                session.query(ProjectModelRecord)
                .filter_by(project_id=project_id)
                .order_by(
                    ProjectModelRecord.version.desc(),
                    ProjectModelRecord.created_at.desc(),
                )
                .all()
            )
            return [self._deserialize_project(record.data) for record in records]
        finally:
            session.close()

    def save_scenario(
        self, state: ScenarioState, actor: str | None = None
    ) -> str:
        """
        Save a ScenarioState (scenario branch) to the database.

        Args:
            state: The ScenarioState to persist
            actor: Optional identifier for who triggered the save

        Returns:
            The record ID
        """
        record_id = str(uuid4())

        session = self.Session()
        try:
            # Get project_id from project_state
            project_state = self.load_project_model_by_state_id(state.project_state_id)
            if not project_state:
                raise ValueError(f"Referenced project state {state.project_state_id} not found")
            project_id = project_state.project_id

            record = ScenarioRecord(
                id=record_id,
                scenario_id=state.scenario_id,
                state_id=state.state_id,
                project_id=project_id,
                title=state.title,
                data=self._serialize(state),
            )
            session.add(record)

            # Audit log
            self._log_audit(
                session,
                entity_type="scenario",
                entity_id=state.scenario_id,
                action="created" if state.parent_state_id is None else "branched",
                actor=actor,
                details={
                    "state_id": state.state_id,
                    "parent_state_id": state.parent_state_id,
                },
            )

            session.commit()
            return record_id
        except (SQLAlchemyError, TypeError, ValueError) as error:
            session.rollback()
            raise ValueError(f"Failed to save scenario: {error}") from error
        finally:
            session.close()

    def load_scenario(self, scenario_id: str) -> ScenarioState | None:
        """Load the latest ScenarioState for a scenario."""
        session = self.Session()
        try:
            record = (
                session.query(ScenarioRecord)
                .filter_by(scenario_id=scenario_id)
                .order_by(ScenarioRecord.created_at.desc())
                .first()
            )

            if record is None:
                return None

            return self._deserialize_scenario(record.data)
        finally:
            session.close()

    def load_scenario_by_state_id(self, state_id: str) -> ScenarioState | None:
        """Load a ScenarioState by its state_id (for specific version)."""
        session = self.Session()
        try:
            record = session.query(ScenarioRecord).filter_by(state_id=state_id).first()
            if record is None:
                return None
            return self._deserialize_scenario(record.data)
        finally:
            session.close()

    def list_scenarios(self, project_id: str) -> list[ScenarioState]:
        """List all scenarios (branches) for a project."""
        session = self.Session()
        try:
            records = (
                session.query(ScenarioRecord)
                .filter_by(project_id=project_id)
                .order_by(ScenarioRecord.created_at.desc())
                .all()
            )
            return [self._deserialize_scenario(record.data) for record in records]
        finally:
            session.close()

    def save_operation(
        self, scenario_id: str, operation_type: str, operation_data: dict
    ) -> str:
        """
        Record an operation for a scenario (supports replay).

        Args:
            scenario_id: Which scenario this operation belongs to
            operation_type: Type of operation (e.g., "challenge_assumption")
            operation_data: Operation parameters as dict

        Returns:
            The operation record ID
        """
        operation_id = str(uuid4())

        session = self.Session()
        try:
            scenario = (
                session.query(ScenarioRecord)
                .filter_by(scenario_id=scenario_id)
                .order_by(ScenarioRecord.created_at.desc())
                .first()
            )
            if scenario is None:
                raise ValueError(f"Scenario {scenario_id!r} not found.")
            record = OperationRecord(
                id=operation_id,
                scenario_id=scenario.id,
                operation_type=operation_type,
                operation_data=json.dumps(operation_data),
            )
            session.add(record)
            session.commit()
            return operation_id
        except (SQLAlchemyError, TypeError, ValueError) as error:
            session.rollback()
            raise ValueError(f"Failed to save operation: {error}") from error
        finally:
            session.close()

    def get_scenario_operations(self, scenario_id: str) -> list[tuple[str, dict]]:
        """
        Get operation history for a scenario (for replay).

        Returns:
            List of (operation_type, operation_data) tuples, ordered by creation
        """
        session = self.Session()
        try:
            scenario_records = (
                session.query(ScenarioRecord)
                .filter_by(scenario_id=scenario_id)
                .all()
            )
            if not scenario_records:
                return []
            record_ids = [scenario.id for scenario in scenario_records]
            records = (
                session.query(OperationRecord)
                .filter(OperationRecord.scenario_id.in_(record_ids))
                .order_by(OperationRecord.created_at.asc())
                .all()
            )
            return [
                (record.operation_type, json.loads(record.operation_data))
                for record in records
            ]
        finally:
            session.close()

    # Private serialization helpers

    @staticmethod
    def _serialize(obj: ProjectModelState | ScenarioState) -> str:
        """Serialize a state object to JSON string."""
        def encode(value: Any) -> Any:
            if is_dataclass(value) and not isinstance(value, type):
                return {
                    "__scenario_type__": "dataclass",
                    "name": type(value).__name__,
                    "fields": {
                        field.name: encode(getattr(value, field.name))
                        for field in fields(value)
                    },
                }
            if isinstance(value, tuple):
                return {
                    "__scenario_type__": "tuple",
                    "items": [encode(item) for item in value],
                }
            if isinstance(value, list):
                return [encode(item) for item in value]
            if isinstance(value, dict):
                return {key: encode(item) for key, item in value.items()}
            if isinstance(value, Enum):
                return {
                    "__scenario_type__": "enum",
                    "name": type(value).__name__,
                    "value": value.value,
                }
            if isinstance(value, datetime):
                return {
                    "__scenario_type__": "datetime",
                    "value": value.isoformat(),
                }
            if isinstance(value, (str, int, float, bool)) or value is None:
                return value
            raise TypeError(f"Cannot serialize value of type {type(value).__name__}.")

        return json.dumps(encode(obj))

    @staticmethod
    def _deserialize_tagged(json_str: str) -> Any:
        dataclass_types = {
            item.__name__: item
            for item in (
                Assumption,
                Bisociation,
                ChangeSignal,
                Consequence,
                CounterfactualCommand,
                Dependency,
                DomainOperationRecord,
                EvidenceSource,
                ExternalUpdate,
                FutureScenario,
                HistoricalEvent,
                ProjectModelState,
                ResponseAction,
                RiskAssessment,
                ScenarioState,
                Variable,
            )
        }
        enum_types = {
            item.__name__: item
            for item in (
                AssumptionStatus,
                ApprovalStatus,
                ClaimBasis,
                EvidenceKind,
                InfluenceDirection,
                RiskStatus,
                ScenarioKind,
                TimeHorizon,
                UncertaintyType,
            )
        }

        def decode(value: Any) -> Any:
            if isinstance(value, list):
                return [decode(item) for item in value]
            if not isinstance(value, dict):
                return value
            tagged_type = value.get("__scenario_type__")
            if tagged_type == "tuple":
                return tuple(decode(item) for item in value["items"])
            if tagged_type == "enum":
                enum_type = enum_types.get(value["name"])
                if enum_type is None:
                    raise ValueError(f"Unknown serialized enum {value['name']!r}.")
                return enum_type(value["value"])
            if tagged_type == "datetime":
                return datetime.fromisoformat(value["value"])
            if tagged_type == "dataclass":
                dataclass_type = dataclass_types.get(value["name"])
                if dataclass_type is None:
                    raise ValueError(
                        f"Unknown serialized dataclass {value['name']!r}."
                    )
                return dataclass_type(
                    **{
                        name: decode(item)
                        for name, item in value.get("fields", {}).items()
                    }
                )
            return {name: decode(item) for name, item in value.items()}

        return decode(json.loads(json_str))

    @staticmethod
    def _deserialize_project(json_str: str) -> ProjectModelState:
        """Deserialize a JSON string to ProjectModelState."""
        data = json.loads(json_str)
        if data.get("__scenario_type__") == "dataclass":
            state = ScenarioRepository._deserialize_tagged(json_str)
            if not isinstance(state, ProjectModelState):
                raise TypeError("Serialized value is not a ProjectModelState.")
            return state


        # Reconstruct dataclass objects from dicts
        if data.get("assumptions"):
            reconstructed = []
            for a in data["assumptions"]:
                if isinstance(a, dict):
                    # Ensure status is an enum
                    if "status" in a and isinstance(a["status"], str):
                        a["status"] = AssumptionStatus(a["status"])
                    reconstructed.append(Assumption(**a))
                else:
                    reconstructed.append(a)
            data["assumptions"] = tuple(reconstructed)

        if data.get("variables"):
            data["variables"] = tuple(
                Variable(**v) if isinstance(v, dict) else v for v in data["variables"]
            )

        if data.get("consequences"):
            reconstructed = []
            for c in data["consequences"]:
                if isinstance(c, dict):
                    if "uncertainty" in c and isinstance(c["uncertainty"], str):
                        c["uncertainty"] = UncertaintyType(c["uncertainty"])
                    reconstructed.append(Consequence(**c))
                else:
                    reconstructed.append(c)
            data["consequences"] = tuple(reconstructed)

        if data.get("dependencies"):
            reconstructed = []
            for d in data["dependencies"]:
                if isinstance(d, dict):
                    # Reconstruct Enums
                    if "direction" in d and isinstance(d["direction"], str):
                        d["direction"] = InfluenceDirection(d["direction"])
                    if "claim_basis" in d and isinstance(d["claim_basis"], str):
                        d["claim_basis"] = ClaimBasis(d["claim_basis"])
                    if "uncertainty" in d and isinstance(d["uncertainty"], str):
                        d["uncertainty"] = UncertaintyType(d["uncertainty"])
                    # Ensure tuple fields
                    if "conditions" in d:
                        d["conditions"] = tuple(d["conditions"]) if d["conditions"] else ()
                    if "evidence_references" in d:
                        d["evidence_references"] = (
                            tuple(d["evidence_references"]) if d["evidence_references"] else ()
                        )
                    reconstructed.append(Dependency(**d))
                else:
                    reconstructed.append(d)
            data["dependencies"] = tuple(reconstructed)

        if data.get("risk_assessments"):
            reconstructed = []
            for r in data["risk_assessments"]:
                if isinstance(r, dict):
                    if "status" in r and isinstance(r["status"], str):
                        r["status"] = RiskStatus(r["status"])
                    # Ensure tuple fields
                    if "related_entity_ids" in r:
                        r["related_entity_ids"] = (
                            tuple(r["related_entity_ids"]) if r["related_entity_ids"] else ()
                        )
                    if "affected_groups" in r:
                        r["affected_groups"] = (
                            tuple(r["affected_groups"]) if r["affected_groups"] else ()
                        )
                    if "evidence_references" in r:
                        r["evidence_references"] = (
                            tuple(r["evidence_references"]) if r["evidence_references"] else ()
                        )
                    reconstructed.append(RiskAssessment(**r))
                else:
                    reconstructed.append(r)
            data["risk_assessments"] = tuple(reconstructed)

        # Support states written by the untagged prototype serializer.
        if data.get("external_updates"):
            reconstructed = []
            for eu in data["external_updates"]:
                if isinstance(eu, dict):
                    # Parse datetime if present
                    if "recorded_at" in eu and isinstance(eu["recorded_at"], str):
                        eu["recorded_at"] = datetime.fromisoformat(eu["recorded_at"])
                    # Ensure tuple fields
                    if "affected_entity_ids" in eu:
                        eu["affected_entity_ids"] = (
                            tuple(eu["affected_entity_ids"]) if eu["affected_entity_ids"] else ()
                        )
                    reconstructed.append(ExternalUpdate(**eu))
                else:
                    reconstructed.append(eu)
            data["external_updates"] = tuple(reconstructed)
        else:
            data["external_updates"] = ()

        # Ensure all tuple fields are tuples
        for key in ["assumptions", "variables", "consequences", "dependencies", "risk_assessments", "external_updates"]:
            if key in data and not isinstance(data[key], tuple):
                data[key] = tuple(data[key]) if data[key] else ()

        return ProjectModelState(**data)

    @staticmethod
    def _deserialize_scenario(json_str: str) -> ScenarioState:
        """Deserialize a JSON string to ScenarioState."""
        data = json.loads(json_str)
        if data.get("__scenario_type__") == "dataclass":
            state = ScenarioRepository._deserialize_tagged(json_str)
            if not isinstance(state, ScenarioState):
                raise TypeError("Serialized value is not a ScenarioState.")
            return state

        # Convert nested tuples back (assumption_status_overrides are tuples of tuples)
        if data.get("assumption_status_overrides"):
            data["assumption_status_overrides"] = tuple(
                (
                    item[0],
                    AssumptionStatus(item[1])
                    if isinstance(item[1], str)
                    else item[1],
                )
                for item in data["assumption_status_overrides"]
            )
        if data.get("variable_overrides"):
            data["variable_overrides"] = tuple(
                tuple(item) if isinstance(item, list) else item
                for item in data["variable_overrides"]
            )
        if data.get("operation_history"):
            data["operation_history"] = tuple(
                DomainOperationRecord(
                    operation_id=item["operation_id"],
                    source_state_id=item["source_state_id"],
                    result_state_id=item["result_state_id"],
                    command=CounterfactualCommand(
                        **{
                            **item["command"],
                            "new_assumption_status": (
                                AssumptionStatus(
                                    item["command"]["new_assumption_status"]
                                )
                                if item["command"].get("new_assumption_status")
                                is not None
                                else None
                            ),
                        }
                    ),
                    previous_value=(
                        AssumptionStatus(item["previous_value"])
                        if item["command"].get("new_assumption_status") is not None
                        else item["previous_value"]
                    ),
                    new_value=(
                        AssumptionStatus(item["new_value"])
                        if item["command"].get("new_assumption_status") is not None
                        else item["new_value"]
                    ),
                )
                if isinstance(item, dict)
                else item
                for item in data["operation_history"]
            )

        # Ensure all tuple fields are tuples
        for key in ["assumption_status_overrides", "variable_overrides", "operation_history"]:
            if key in data and not isinstance(data[key], tuple):
                data[key] = tuple(data[key]) if data[key] else ()

        return ScenarioState(**data)

    @staticmethod
    def _log_audit(
        session,
        entity_type: str,
        entity_id: str,
        action: str,
        actor: str | None = None,
        details: dict | None = None,
    ) -> None:
        """Create an audit log entry."""
        record = AuditLogRecord(
            id=str(uuid4()),
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            actor=actor,
            details=json.dumps(details) if details else None,
        )
        session.add(record)

    def close(self) -> None:
        """Close database connection (call when done)."""
        self.engine.dispose()
