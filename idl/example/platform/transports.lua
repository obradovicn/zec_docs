-- platform/transports.lua · owner: platform team
-- How channels are carried. A topic names one of these; room for its readers is stated on the topic.
transport "shm"        { kind = "zec_direct" }                -- zero copy in shared memory
transport "shm_sealed" { kind = "zec_direct", seal = true }   -- and a published buffer is read-only for its publisher
