-- dZENcode Comments — DB schema (MySQL dialect for Workbench import).
-- Production deployment uses PostgreSQL (see docker-compose.yml / Django ORM).

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS comments_attachment;
DROP TABLE IF EXISTS comments_comment;
DROP TABLE IF EXISTS comments_author;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE comments_author (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    user_name   VARCHAR(64)  NOT NULL,
    email       VARCHAR(254) NOT NULL,
    home_page   VARCHAR(200) NOT NULL DEFAULT '',
    PRIMARY KEY (id),
    UNIQUE KEY uniq_author_user_email (user_name, email),
    KEY idx_author_user_name (user_name),
    KEY idx_author_email (email)
) ENGINE=InnoDB;

CREATE TABLE comments_comment (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    author_id   BIGINT       NOT NULL,
    parent_id   BIGINT       NULL,
    text        TEXT         NOT NULL,
    text_safe   TEXT         NOT NULL,
    created_at  DATETIME(6)  NOT NULL,
    PRIMARY KEY (id),
    KEY idx_comment_created_at (created_at DESC),
    KEY idx_comment_parent (parent_id),
    CONSTRAINT fk_comment_author FOREIGN KEY (author_id) REFERENCES comments_author (id) ON DELETE CASCADE,
    CONSTRAINT fk_comment_parent FOREIGN KEY (parent_id) REFERENCES comments_comment (id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE comments_attachment (
    id            BIGINT       NOT NULL AUTO_INCREMENT,
    comment_id    BIGINT       NOT NULL,
    kind          VARCHAR(10)  NOT NULL,
    file          VARCHAR(100) NOT NULL,
    original_name VARCHAR(255) NOT NULL,
    size_bytes    INT UNSIGNED NOT NULL,
    created_at    DATETIME(6)  NOT NULL,
    PRIMARY KEY (id),
    KEY idx_attachment_comment (comment_id),
    CONSTRAINT fk_attachment_comment FOREIGN KEY (comment_id) REFERENCES comments_comment (id) ON DELETE CASCADE
) ENGINE=InnoDB;
