CREATE TABLE approval (
    approval_id CHAR(36) PRIMARY KEY,

    rec_id CHAR(36) NOT NULL,

    approver VARCHAR(100) NOT NULL,

    decision VARCHAR(10) NOT NULL,

    reason TEXT,

    decided_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_approval_recommendation
        FOREIGN KEY (rec_id)
        REFERENCES replenishment_rec(rec_id),

    CONSTRAINT chk_approval_decision
        CHECK (decision IN ('approve', 'reject'))
);

DESCRIBE approval;