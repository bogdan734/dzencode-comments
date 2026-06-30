# ER diagram (text form)

```
Author  1 ──< many  Comment  1 ──< many  Attachment
                       │
                       └──< many  Comment (self FK: parent_id, cascade replies)
```

## Tables

**Author** — identifies a commenter without forcing registration.
- `id` PK
- `user_name` (latin + digits)
- `email`
- `home_page` (optional URL)
- UNIQUE (user_name, email)

**Comment** — single comment node in the cascade.
- `id` PK
- `author_id` FK → Author
- `parent_id` FK → Comment (nullable, self-reference)
- `text` (raw user input, kept for audit)
- `text_safe` (bleach-sanitized HTML — what's rendered)
- `created_at`

**Attachment** — image or text file attached to a comment.
- `id` PK
- `comment_id` FK → Comment
- `kind` ('image' | 'text')
- `file` (storage path)
- `original_name`
- `size_bytes`
- `created_at`

## Notes
- Top-level comments query: `WHERE parent_id IS NULL ORDER BY <sort> LIMIT 25 OFFSET ?`
- Replies query for a node: `WHERE parent_id = ? ORDER BY created_at ASC`
- Default sort: `-created_at` (LIFO).
- All writes go through Django ORM with parameterized queries — no SQLi surface.
- Render path: text → bleach → text_safe → Vue `v-html`. No `eval`, no DOM injection from raw text.
