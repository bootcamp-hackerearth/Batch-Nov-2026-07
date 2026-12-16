CREATE TABLE IF NOT EXISTS approval (
    approval_id CHAR(36) NOT NULL,
    rec_id CHAR(36) NOT NULL,
    approver TEXT NOT NULL,
    decision VARCHAR(10) NOT NULL,
    reason TEXT NULL,
    decided_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_approval
        PRIMARY KEY (approval_id),

    CONSTRAINT fk_approval_rec_id
        FOREIGN KEY (rec_id)
        REFERENCES replenishment_rec (rec_id),

    CONSTRAINT ck_approval_decision
        CHECK (decision IN ('approve', 'reject')),

    CONSTRAINT ck_approval_reason_required
        CHECK (decision != 'reject' OR reason IS NOT NULL)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;