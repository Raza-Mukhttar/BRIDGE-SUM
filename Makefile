GPUS ?= 0 1 2 3 4
export GPUS

.PHONY: main dcr ablations controls sensitivity writer refeed planted cost numbers tables figures test all

main:        ; bash experiments/held_out_main.sh
dcr:         ; bash experiments/dcr_configurations.sh
ablations:   ; bash experiments/ablations.sh
controls:    ; bash experiments/deletion_and_append.sh
sensitivity: ; bash experiments/sensitivity.sh
writer:      ; bash experiments/larger_writer.sh
refeed:      ; bash experiments/refeed_revised_subset.sh
planted:     ; bash experiments/planted_errors.sh
cost:        ; bash experiments/cost.sh
numbers:     ; bash experiments/paper_numbers.sh
tables:      ; bash experiments/paper_numbers.sh tables reports planted
figures:     ; bash experiments/paper_numbers.sh figures
test:        ; python -m pytest

all: main dcr ablations controls sensitivity writer refeed planted numbers
