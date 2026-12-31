"""Initial MetaEquiv MySQL schema

Revision ID: 0001_initial
Revises: 
Create Date: 2026-12-24
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(64), nullable=False, server_default="Institutional Reviewer"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "research_papers",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("short_code", sa.String(64), nullable=False, index=True),
        sa.Column("category", sa.String(100), nullable=False, server_default="Swarm-based"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("filename", sa.String(255), nullable=True),
        sa.Column("file_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("extraction_status", sa.String(64), nullable=False, server_default="complete"),
        sa.Column("extraction_warnings", sa.JSON(), nullable=True),
        sa.Column("is_reference", sa.Boolean(), nullable=False, server_default=sa.false(), index=True),
        sa.Column("citation", sa.String(255), nullable=True),
        sa.Column("author", sa.String(150), nullable=True),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "extracted_equations",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("paper_id", sa.Integer(), sa.ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("equation_index", sa.Integer(), nullable=False),
        sa.Column("equation_number", sa.String(32), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("latex_text", sa.Text(), nullable=True),
        sa.Column("canonical_text", sa.Text(), nullable=True),
        sa.Column("sympy_repr", sa.Text(), nullable=True),
        sa.Column("context_text", sa.Text(), nullable=True),
        sa.Column("operators", sa.JSON(), nullable=True),
        sa.Column("symbols", sa.JSON(), nullable=True),
        sa.Column("is_valid_sympy", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "algorithm_features",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("paper_id", sa.Integer(), sa.ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("position_update_mechanism", sa.String(255), nullable=True),
        sa.Column("velocity_update_mechanism", sa.String(255), nullable=True),
        sa.Column("population_initialization", sa.String(255), nullable=True),
        sa.Column("search_operators", sa.JSON(), nullable=True),
        sa.Column("exploration_mechanisms", sa.JSON(), nullable=True),
        sa.Column("exploitation_mechanisms", sa.JSON(), nullable=True),
        sa.Column("parameter_adaptation", sa.String(255), nullable=True),
        sa.Column("boundary_handling", sa.String(255), nullable=True),
        sa.Column("fitness_evaluation", sa.String(255), nullable=True),
        sa.Column("selection_strategy", sa.String(255), nullable=True),
        sa.Column("workflow_type", sa.String(255), nullable=True),
        sa.Column("feature_vector", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "analysis_results",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("report_code", sa.String(32), nullable=False, unique=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("paper_a_id", sa.Integer(), sa.ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("paper_b_id", sa.Integer(), sa.ForeignKey("research_papers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("compared_references", sa.JSON(), nullable=True),
        sa.Column("overall_similarity", sa.Float(), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("novelty_classification", sa.String(64), nullable=False),
        sa.Column("weights", sa.JSON(), nullable=True),
        sa.Column("dimension_scores", sa.JSON(), nullable=True),
        sa.Column("dimensions_12", sa.JSON(), nullable=True),
        sa.Column("matching_equations", sa.JSON(), nullable=True),
        sa.Column("different_equations", sa.JSON(), nullable=True),
        sa.Column("matching_operators", sa.JSON(), nullable=True),
        sa.Column("different_operators", sa.JSON(), nullable=True),
        sa.Column("structural_similarities", sa.JSON(), nullable=True),
        sa.Column("important_differences", sa.JSON(), nullable=True),
        sa.Column("novelty_criteria", sa.JSON(), nullable=True),
        sa.Column("novelty_explanation", sa.Text(), nullable=False),
        sa.Column("other_references_checked", sa.JSON(), nullable=True),
        sa.Column("extraction_incomplete", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("warnings", sa.JSON(), nullable=True),
        sa.Column("researcher_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "comparison_history",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("analysis_id", sa.Integer(), sa.ForeignKey("analysis_results.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("action_type", sa.String(64), nullable=False, server_default="comparison_completed"),
        sa.Column("summary", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("comparison_history")
    op.drop_table("analysis_results")
    op.drop_table("algorithm_features")
    op.drop_table("extracted_equations")
    op.drop_table("research_papers")
    op.drop_table("users")
