GPUS ?= 0 1 2 3 4
export GPUS

.PHONY: data main dcr ablations sensitivity controls writer planted results all

data:        ; python -m data.download all
main:        ; bash experiments/held_out_main.sh
dcr:         ; bash experiments/dcr_configurations.sh
ablations:   ; bash experiments/ablations.sh
sensitivity: ; bash experiments/sensitivity.sh
controls:    ; bash experiments/deletion_and_append.sh
writer:      ; bash experiments/larger_writer.sh
planted:     ; bash experiments/planted_errors.sh
results:     ; bash experiments/tables_and_figures.sh

all: main dcr ablations sensitivity controls writer planted results
