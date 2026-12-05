"""Create the six tables from the Tweeter ER diagram.

Revision ID: 0001_initial_tables
Revises:
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("contact", sa.String(255), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("country", sa.String(80), nullable=False),
        sa.UniqueConstraint("contact", name="uq_users_contact"),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_users_name"),
        sa.CheckConstraint("length(trim(contact)) > 0", name="ck_users_contact"),
        sa.CheckConstraint("age BETWEEN 13 AND 120", name="ck_users_age"),
        sa.CheckConstraint("length(trim(country)) > 0", name="ck_users_country"),
    )
    op.create_table(
        "tweets",
        sa.Column("tweet_id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.CheckConstraint("length(trim(body)) BETWEEN 1 AND 500", name="ck_tweets_body"),
    )
    op.create_table(
        "follows",
        sa.Column("follower_id", sa.Integer(), nullable=False),
        sa.Column("followee_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("follower_id", "followee_id"),
        sa.ForeignKeyConstraint(["follower_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["followee_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.CheckConstraint("follower_id <> followee_id", name="ck_follows_not_self"),
    )
    op.create_table(
        "likes",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("tweet_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "tweet_id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tweet_id"], ["tweets.tweet_id"], ondelete="CASCADE"),
    )
    op.create_table(
        "comments",
        sa.Column("comment_id", sa.Integer(), sa.Identity(), primary_key=True),
        sa.Column("tweet_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["tweet_id"], ["tweets.tweet_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.CheckConstraint("length(trim(body)) BETWEEN 1 AND 500", name="ck_comments_body"),
    )
    op.create_table(
        "retweets",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("tweet_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("user_id", "tweet_id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tweet_id"], ["tweets.tweet_id"], ondelete="CASCADE"),
    )
    op.create_index("ix_tweets_feed", "tweets", ["created_at", "tweet_id"])
    op.create_index("ix_follows_followee", "follows", ["followee_id"])
    op.create_index("ix_likes_tweet", "likes", ["tweet_id"])
    op.create_index("ix_comments_tweet", "comments", ["tweet_id", "created_at", "comment_id"])
    op.create_index("ix_retweets_tweet", "retweets", ["tweet_id"])


def downgrade() -> None:
    op.drop_index("ix_retweets_tweet", table_name="retweets")
    op.drop_index("ix_comments_tweet", table_name="comments")
    op.drop_index("ix_likes_tweet", table_name="likes")
    op.drop_index("ix_follows_followee", table_name="follows")
    op.drop_index("ix_tweets_feed", table_name="tweets")
    op.drop_table("retweets")
    op.drop_table("comments")
    op.drop_table("likes")
    op.drop_table("follows")
    op.drop_table("tweets")
    op.drop_table("users")
