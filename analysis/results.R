# Final results: heuristic (5 seeds) and solver, per instance.
# Usage: Rscript analysis/results.R HEUR_RUN_ID SOLVER_RUN_ID [COMPARE_RUN_ID]
# COMPARE_RUN_ID: optional second heuristic run (e.g. shorter time limit)
# shown as an extra series in desvio.pdf.
# Reads results/heuristic/<id>/runs.csv, results/heuristic/<id>/trace/,
# results/solver/<id>/summary.csv and data/bkv.csv.
# Writes report/tables/results.tex, report/figures/desvio.pdf,
# report/figures/convergencia.pdf, results/analysis/results-summary-<HEUR_RUN_ID>.csv.
# Maximization: improvement = 100 (SF - SI) / SI, deviation = 100 (BKV - SF) / BKV
# (negative deviation = better than BKV); solver gap = 100 (bound - obj) / obj.

suppressPackageStartupMessages({
  library(dplyr); library(readr); library(ggplot2); library(tidyr)
  library(purrr)
})

args <- commandArgs(trailingOnly = TRUE)
heur_id <- args[1]; solver_id <- args[2]
cmp_id <- if (length(args) >= 3) args[3] else NA
bkv <- read_csv("data/bkv.csv", show_col_types = FALSE)
heur <- read_csv(file.path("results/heuristic", heur_id, "runs.csv"),
                 show_col_types = FALSE) |>
  left_join(bkv, by = "instance") |>
  mutate(impr = 100 * (SF - SI) / SI, dev = 100 * (bkv - SF) / bkv)
solv <- read_csv(file.path("results/solver", solver_id, "summary.csv"),
                 show_col_types = FALSE) |>
  left_join(bkv, by = "instance") |>
  mutate(gap = 100 * (bound - obj) / obj, dev = 100 * (bkv - obj) / bkv)

stopifnot(all(table(heur$instance) == 5))  # 5 seeds per instance

summ <- heur |>
  group_by(instance, n, bkv) |>
  summarise(SI = mean(SI), SF_mean = mean(SF), SF_sd = sd(SF),
            SF_best = max(SF), impr = mean(impr), dev_mean = mean(dev),
            dev_best = min(dev),
            # count before 'time' is replaced by its mean below
            stop_time = sum(time >= max_time - 0.5),
            time = mean(time), time_best = mean(time_best), runs = n(),
            .groups = "drop") |>
  left_join(solv |> select(instance, s_obj = obj, s_bound = bound,
                           s_gap = gap, s_time = time, s_status = status,
                           s_dev = dev),
            by = "instance")
dir.create("results/analysis", showWarnings = FALSE, recursive = TRUE)
write_csv(summ, file.path("results/analysis",
                          paste0("results-summary-", heur_id, ".csv")))
print(as.data.frame(summ))

# ---------------------------------------------------------------- table
fi <- function(x) formatC(round(x), format = "d", big.mark = ".",
                          decimal.mark = ",")
fd <- function(x, d = 2) sub("^-", "$-$", formatC(x, format = "f", digits = d,
                                              decimal.mark = ","))
# solver gaps can be huge when only a poor solution was found
fgap <- function(x) ifelse(x >= 1000, "$>$1.000", fd(x))
bold <- function(s, cond) ifelse(cond, paste0("\\textbf{", s, "}"), s)
lines <- c(
  "\\begin{tabular}{lrrrrrrrrrrr}", "\\toprule",
  " & & \\multicolumn{6}{c}{IGA (5 sementes)} & \\multicolumn{4}{c}{HiGHS} \\\\",
  "\\cmidrule(lr){3-8}\\cmidrule(lr){9-12}",
  "Inst. & BKV & SI & SF médio & SF melhor & Melh. (\\%) & Desv. (\\%) & T (s) & Valor & Limite & Gap (\\%) & T (s) \\\\",
  "\\midrule")
for (i in seq_len(nrow(summ))) {
  r <- summ[i, ]
  top <- max(r$SF_best, r$s_obj, na.rm = TRUE)
  lines <- c(lines, paste(
    sub("jifc", "", r$instance), fi(r$bkv), fi(r$SI), fi(r$SF_mean),
    bold(fi(r$SF_best), r$SF_best == top), fd(r$impr), fd(r$dev_mean),
    fd(r$time, 1), bold(fi(r$s_obj), r$s_obj == top), fi(r$s_bound),
    fgap(r$s_gap), fd(r$s_time, 0), sep = " & ") |> paste("\\\\"))
}
avg <- summ |> summarise(impr = mean(impr), dev = mean(dev_mean),
                         time = mean(time), gap = mean(s_gap),
                         stime = mean(s_time))
lines <- c(lines, "\\midrule", paste(
  "Média", "", "", "", "", fd(avg$impr), fd(avg$dev), fd(avg$time, 1),
  "", "", "", fd(avg$stime, 0), sep = " & ") |> paste("\\\\"),
  "\\bottomrule", "\\end{tabular}")
dir.create("report/tables", showWarnings = FALSE, recursive = TRUE)
writeLines(lines, "report/tables/results.tex")

# ---------------------------------------------------------------- figures
theme_set(theme_bw(base_size = 16) +
            theme(legend.position = "top",
                  panel.grid.minor = element_blank()))
tl <- function(h) paste0(format(max(h$max_time)), " s")
pts <- bind_rows(
  heur |> transmute(instance, metodo = paste("IGA", tl(heur)), dev),
  solv |> transmute(instance, metodo = "HiGHS (3600 s)", dev))
cols <- c("#f47230", "#257de0")
if (!is.na(cmp_id)) {
  cmp <- read_csv(file.path("results/heuristic", cmp_id, "runs.csv"),
                  show_col_types = FALSE) |>
    left_join(bkv, by = "instance") |>
    mutate(dev = 100 * (bkv - SF) / bkv)
  pts <- bind_rows(pts, cmp |> transmute(instance,
                                         metodo = paste("IGA", tl(cmp)), dev))
  cols <- c(cols, "#8c8c8c")
}
# legend order: main IGA run, comparison IGA run, solver
lev <- unique(pts$metodo)
lev <- c(setdiff(lev, "HiGHS (3600 s)"), "HiGHS (3600 s)")
cols <- c("#f47230", if (!is.na(cmp_id)) "#8c8c8c", "#257de0")
pts <- pts |> mutate(metodo = factor(metodo, levels = lev))
# solver values far below the BKV would flatten the plot: they are drawn
# as an upward arrow at the top of the panel (value off scale), with the
# real deviation written above it
ytop <- 12
inst_lev <- sort(unique(sub("jifc", "", pts$instance)))
ngrp <- length(lev)
clipped <- pts |> filter(dev > ytop) |>
  mutate(lab = paste0(formatC(dev, format = "f", digits = 0), "%"),
         x = match(sub("jifc", "", instance), inst_lev) +
           0.5 * (match(as.character(metodo), lev) - (ngrp + 1) / 2) / ngrp)
g <- ggplot(pts |> filter(dev <= ytop),
            aes(factor(sub("jifc", "", instance), levels = inst_lev), dev)) +
  geom_hline(yintercept = 0, linetype = "dashed", colour = "grey40") +
  geom_point(aes(colour = metodo, shape = metodo), size = 3,
             position = position_dodge(width = 0.5), alpha = 0.85) +
  geom_segment(data = clipped, aes(x = x, xend = x, y = ytop - 3,
                                   yend = ytop + 0.5),
               inherit.aes = FALSE, colour = cols[length(cols)],
               linewidth = 1.1,
               arrow = arrow(length = unit(0.25, "cm"), type = "closed")) +
  geom_text(data = clipped, aes(x = x, y = ytop + 2, label = lab),
            inherit.aes = FALSE, size = 4, colour = "grey20") +
  scale_x_discrete(drop = FALSE) +
  scale_y_continuous(limits = c(NA, ytop + 3),
                     breaks = seq(-10, ytop, by = 5)) +
  scale_colour_manual(values = cols, drop = FALSE) +
  scale_shape_discrete(drop = FALSE) +
  labs(x = "instância", y = "desvio do BKV (%)", colour = NULL,
       shape = NULL)
dir.create("report/figures", showWarnings = FALSE, recursive = TRUE)
ggsave("report/figures/desvio.pdf", g, width = 10, height = 4.2)
dir.create("slides/figures", showWarnings = FALSE, recursive = TRUE)
slide_theme <- theme_bw(base_size = 24) +
  theme(legend.position = "top", panel.grid.minor = element_blank())
ggsave("slides/figures/desvio.pdf", g + slide_theme, width = 9, height = 4.3)

# convergence: best value over time, one panel per instance (n = 2000)
tr_dir <- file.path("results/heuristic", heur_id, "trace")
tr <- list.files(tr_dir, pattern = "\\.csv$", full.names = TRUE) |>
  map_dfr(function(f) {
    b <- basename(f)
    read_csv(f, show_col_types = FALSE) |>
      mutate(instance = sub("_.*", "", b),
             seed = as.integer(sub(".*_s([0-9]+)_.*", "\\1", b)))
  }) |>
  left_join(bkv, by = "instance") |>
  mutate(dev = 100 * (bkv - best) / bkv)
sel <- c("jifc01", "jifc05", "jifc09", "jifc04", "jifc08", "jifc12")
g2 <- tr |> filter(instance %in% sel) |>
  mutate(instance = factor(instance, levels = sel)) |>
  ggplot(aes(time, dev, group = seed, colour = factor(seed))) +
  geom_hline(yintercept = 0, linetype = "dashed", colour = "grey40") +
  geom_step(linewidth = 0.7) +
  facet_wrap(~instance, nrow = 2, scales = "free_y") +
  labs(x = "tempo (s)", y = "desvio do BKV (%)", colour = "semente")
ggsave("report/figures/convergencia.pdf", g2, width = 10, height = 5.5)
ggsave("slides/figures/convergencia.pdf", g2 + slide_theme, width = 9,
       height = 5.2)
