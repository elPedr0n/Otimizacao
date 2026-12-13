# Calibration of the IGA: destroy mode x alpha x beta (and refill move).
# Usage: Rscript analysis/calibration.R RUN_ID [RUN_ID ...]
# Reads results/heuristic/<id>/runs.csv and data/bkv.csv.
# Writes report/figures/calibracao.pdf, report/tables/calibration.tex and
# results/analysis/calibration-summary-<last RUN_ID>.csv (never overwritten).
# Deviation from BKV (maximization): dev = 100 * (BKV - SF) / BKV.

suppressPackageStartupMessages({
  library(dplyr); library(readr); library(ggplot2); library(tidyr)
})

args <- commandArgs(trailingOnly = TRUE)

bkv <- read_csv("data/bkv.csv", show_col_types = FALSE)
read_runs <- function(id) {
  r <- read_csv(file.path("results/heuristic", id, "runs.csv"),
                show_col_types = FALSE) |>
    left_join(bkv, by = "instance") |>
    mutate(dev = 100 * (bkv - SF) / bkv)
  # the calibration run predates the refill option: it ran without it
  if (!"refill" %in% names(r)) r$refill <- 0
  r
}
runs <- bind_rows(lapply(args, read_runs))

# one value per configuration: mean over instances and seeds
summ <- runs |>
  group_by(destroy, alpha, beta, refill) |>
  summarise(dev_mean = mean(dev), dev_sd = sd(dev), n = n(),
            time_mean = mean(time), iters_mean = mean(iterations),
            stop_by_time = mean(time >= max_time - 0.5),
            .groups = "drop") |>
  arrange(dev_mean)
dir.create("results/analysis", showWarnings = FALSE, recursive = TRUE)
out_csv <- file.path("results/analysis",
                     paste0("calibration-summary-", tail(args, 1), ".csv"))
write_csv(summ, out_csv)
print(summ, n = 20)

# figure: deviation per beta, one panel per destroy mode (with and
# without the refill move), one line per alpha
mode_lab <- c(leaves = "leaves", budget = "budget",
              subtree = "subtree (proposta)")
panels <- c("leaves", "budget", "subtree (proposta)",
            "leaves + refill", "budget + refill", "subtree + refill")
plot_df <- runs |>
  group_by(destroy, alpha, beta, refill, instance) |>
  summarise(dev = mean(dev), .groups = "drop") |>
  group_by(destroy, alpha, beta, refill) |>
  summarise(m = mean(dev), .groups = "drop") |>
  mutate(panel = paste0(ifelse(refill == 1, sub(" \\(proposta\\)", "", mode_lab[destroy]), mode_lab[destroy]),
                        ifelse(refill == 1, " + refill", "")),
         panel = factor(panel, levels = panels),
         alpha = factor(alpha))
# the two best configurations (a tie within seed variation), ringed and
# labelled, each in its own panel
best_pt <- head(plot_df[order(plot_df$m), ], 2)
best_pt$lab <- paste0("",
                      formatC(best_pt$m, format = "f", digits = 3,
                              decimal.mark = ","), "%")
g <- ggplot(plot_df, aes(beta, m, colour = alpha, shape = alpha)) +
  geom_hline(yintercept = 0, linetype = "dashed", colour = "grey50") +
  geom_line(linewidth = 0.8) + geom_point(size = 3) +
  geom_point(data = best_pt, aes(beta, m), inherit.aes = FALSE,
             shape = 21, size = 7, stroke = 1.3, colour = "black") +
  geom_label(data = best_pt, aes(beta, m, label = lab),
             inherit.aes = FALSE, colour = "black", size = 5,
             fill = "white", label.size = 0, hjust = -0.1,
             nudge_y = 1.3) +
  facet_wrap(~panel, nrow = 2) +
  scale_x_continuous(breaks = c(0.05, 0.1, 0.2, 0.3)) +
  # categorical palette (Okabe-Ito based, wine instead of black), checked
  # with the dataviz validate_palette.js script: CVD-safe on white
  scale_colour_manual(values = c("#882255", "#E69F00", "#56B4E9",
                                 "#009E73", "#D55E00", "#CC79A7")) +
  labs(x = expression(beta),
       y = "desvio médio do BKV (%)\n(menor é melhor)",
       colour = expression(alpha), shape = expression(alpha)) +
  theme_bw(base_size = 16) +
  theme(legend.position = "top", panel.grid.minor = element_blank())
dir.create("report/figures", showWarnings = FALSE, recursive = TRUE)
ggsave("report/figures/calibracao.pdf", g, width = 10, height = 6.5)
# slide version: smaller page, so text is relatively larger
dir.create("slides/figures", showWarnings = FALSE, recursive = TRUE)
short <- c("leaves", "budget", "subtree", "leaves + refill",
           "budget + refill", "subtree + refill")
names(short) <- panels
g_s <- g %+% mutate(plot_df, panel = factor(short[as.character(panel)],
                                             levels = short)) +
  scale_x_continuous(breaks = c(0.05, 0.2)) +
  theme_bw(base_size = 26) +
  theme(legend.position = "right", panel.grid.minor = element_blank())
ggsave("slides/figures/calibracao.pdf", g_s, width = 12, height = 6.2)

# table: best configurations (LaTeX, numbers right aligned)
best <- head(summ, 3)
fmt <- function(x, d) formatC(x, format = "f", digits = d, decimal.mark = ",")
mode_tab <- c(leaves = "\\emph{leaves}", budget = "\\emph{budget}",
              subtree = "\\emph{subtree}")
lines <- c(
  "\\begin{tabular}{llrrrrr}", "\\toprule",
  "Destruição & \\emph{refill} & $\\alpha$ & $\\beta$ & Desvio (\\%) & Iterações & Tempo (s) \\\\",
  "\\midrule")
for (i in seq_len(nrow(best))) {
  r <- best[i, ]
  dev <- fmt(r$dev_mean, 3)
  if (i == 1) dev <- paste0("\\textbf{", dev, "}")
  lines <- c(lines, sprintf("%s & %s & %s & %s & %s & %s & %s \\\\",
    mode_tab[r$destroy], ifelse(r$refill == 1, "sim", "não"),
    fmt(r$alpha, 2), fmt(r$beta, 2), dev,
    formatC(round(r$iters_mean), format = "d", big.mark = ".", decimal.mark = ","),
    fmt(r$time_mean, 1)))
}
lines <- c(lines, "\\bottomrule", "\\end{tabular}")
dir.create("report/tables", showWarnings = FALSE, recursive = TRUE)
writeLines(lines, "report/tables/calibration.tex")
