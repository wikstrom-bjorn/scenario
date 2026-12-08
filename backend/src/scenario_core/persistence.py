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
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

from .models import ProjectModelState, ScenarioState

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
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ScenarioRecord(Base):
    """ORM model for persisted ScenarioState"""

    __tablename__ = "scenarios"

    id = Column(String(255), primary_key=True)
    scenario_id = Column(String(255), unique=True, nullable=False, index=True)
    state_id = Column(String(255), nullable=False, index=True)
    project_id = Column(String(255), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    data = Column(Text, nullable=False)  # JSON-serialized ScenarioState
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class OperationRecord(Base):
    """ORM model for operation history (supports replay)"""

    __tablename__ = "operations"

    id = Column(String(255), primary_key=True)
    scenario_id = Column(String(255), ForeignKey("scenarios.id"), nullable=False)
    operation_type = Column(String(255), nullable=False)
    # JSON-serialized operation parameters (e.g., {"assumption_id": "...", "new_status": "..."})
    operation_data = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AuditLogRecord(Base):
    """ORM model for audit trail (who did what when)"""

    __tablename__ = "audit_log"

    id = Column(String(255), primary_key=True)
    entity_type = Column(String(255), nullable=False)  # "project" or "scenario"
    entity_id = Column(String(255), nullable=False, index=True)
    action = Column(String(255), nullable=False)  # "created", "modified", "branched"
    actor = Column(String(255), nullable=True)  # Optional user/system identifier
    details = Column(Text, nullable=True)  # JSON-serialized context
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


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

    def save_project_model(
        self, state: ProjectModelState, actor: Optional[str] = None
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
        except Exception as e:
            session.rollback()
            raise ValueError(f"Failed to save project model: {e}")
        finally:
            session.close()

    def load_project_model(self, project_id: str) -> Optional[ProjectModelState]:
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
                .order_by(ProjectModelRecord.created_at.desc())
                .first()
            )

            if record is None:
                return None

            return self._deserialize_project(record.data)
        finally:
            session.close()

    def load_project_model_by_state_id(self, state_id: str) -> Optional[ProjectModelState]:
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
                .order_by(ProjectModelRecord.created_at.desc())
                .all()
            )
            return [self._deserialize_project(record.data) for record in records]
        finally:
            session.close()

    def save_scenario(
        self, state: ScenarioState, actor: Optional[str] = None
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
        except Exception as e:
            session.rollback()
            raise ValueError(f"Failed to save scenario: {e}")
        finally:
            session.close()

    def load_scenario(self, scenario_id: str) -> Optional[ScenarioState]:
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

    def load_scenario_by_state_id(self, state_id: str) -> Optional[ScenarioState]:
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
            record = OperationRecord(
                id=operation_id,
                scenario_id=scenario_id,
                operation_type=operation_type,
                operation_data=json.dumps(operation_data),
            )
            session.add(record)
            session.commit()
            return operation_id
        except Exception as e:
            session.rollback()
            raise ValueError(f"Failed to save operation: {e}")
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
            records = (
                session.query(OperationRecord)
                .filter_by(scenario_id=scenario_id)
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
        # Convert dataclass to dict, then to JSON
        # Note: This is a simple implementation; production would need custom serializer
        # for handling all types (Enum, etc.)
        def _obj_to_dict(o):
            if hasattr(o, "__dataclass_fields__"):
                result = {}
                for field_name, field in o.__dataclass_fields__.items():
                    value = getattr(o, field_name)
                    result[field_name] = _obj_to_dict(value)
                return result
            elif isinstance(o, (list, tuple)):
                return [_obj_to_dict(item) for item in o]
            elif isinstance(o, dict):
                return {k: _obj_to_dict(v) for k, v in o.items()}
            elif hasattr(o, "value"):  # Enum
                return o.value
            else:
                return o

        return json.dumps(_obj_to_dict(obj))

    @staticmethod
    def _deserialize_project(json_str: str) -> ProjectModelState:
        """Deserialize a JSON string to ProjectModelState."""
        from scenario_core.models import (
            Assumption,
            AssumptionStatus,
            Consequence,
            Dependency,
            RiskAssessment,
            RiskStatus,
            Variable,
            UncertaintyType,
            InfluenceDirection,
            ClaimBasis,
        )

        data = json.loads(json_str)

        # Reconstruct dataclass objects from dicts
        if "assumptions" in data and data["assumptions"]:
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

        if "variables" in data and data["variables"]:
            data["variables"] = tuple(
                Variable(**v) if isinstance(v, dict) else v for v in data["variables"]
            )

        if "consequences" in data and data["consequences"]:
            reconstructed = []
            for c in data["consequences"]:
                if isinstance(c, dict):
                    if "uncertainty" in c and isinstance(c["uncertainty"], str):
                        c["uncertainty"] = UncertaintyType(c["uncertainty"])
                    reconstructed.append(Consequence(**c))
                else:
                    reconstructed.append(c)
            data["consequences"] = tuple(reconstructed)

        if "dependencies" in data and data["dependencies"]:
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

        if "risk_assessments" in data and data["risk_assessments"]:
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

        # external_updates requires special handling (has nested datetime)
        if "external_updates" in data and data["external_updates"]:
            from scenario_core.models import ExternalUpdate
            from datetime import datetime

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

        # Convert nested tuples back (assumption_status_overrides are tuples of tuples)
        if "assumption_status_overrides" in data and data["assumption_status_overrides"]:
            data["assumption_status_overrides"] = tuple(
                tuple(item) if isinstance(item, list) else item
                for item in data["assumption_status_overrides"]
            )
        if "variable_overrides" in data and data["variable_overrides"]:
            data["variable_overrides"] = tuple(
                tuple(item) if isinstance(item, list) else item
                for item in data["variable_overrides"]
            )
        if "operation_history" in data and data["operation_history"]:
            data["operation_history"] = tuple(data["operation_history"])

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
        actor: Optional[str] = None,
        details: Optional[dict] = None,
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
