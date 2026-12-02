args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2) stop("Expected features.csv and output directory")
raw <- read.csv(args[1], fileEncoding = "UTF-8-BOM", colClasses = "character", check.names = FALSE)
if (!all(c("case_id", "group") %in% names(raw))) stop("Required columns: case_id and group")
if (anyNA(raw$case_id) || anyNA(raw$group) || any(!nzchar(raw$case_id)) || any(!nzchar(raw$group))) stop("Case IDs and groups must not be empty")
if (any(vapply(split(raw$group, raw$case_id), function(x) length(unique(x)) != 1L, logical(1)))) stop("Each case must belong to exactly one group")
id_cols <- c("dataset_id", "image_id", "case_id", "case_index", "group", "modality")
metrics <- setdiff(names(raw), id_cols)
for (metric in metrics) raw[[metric]] <- suppressWarnings(as.numeric(raw[[metric]]))
metrics <- metrics[vapply(raw[metrics], function(x) any(is.finite(x)), logical(1))]
if (!length(metrics)) stop("No numeric features to analyze")
mean_finite <- function(values) { values <- values[is.finite(values)]; if (length(values)) mean(values) else NA_real_ }
case <- aggregate(raw[metrics], list(case_id = raw$case_id, group = raw$group), mean_finite)
counts <- table(case$group)
if (length(counts) < 2L || any(counts < 3L)) stop("Analysis requires at least two groups with at least three independent cases per group")
results <- lapply(metrics, function(metric) {
    groups <- lapply(split(case[[metric]], case$group), function(v) v[is.finite(v)])
    valid <- all(lengths(groups) >= 3L)
    p <- NA_real_
    if (valid) {
        if (length(unique(unlist(groups))) == 1L) p <- 1
        else p <- if (length(groups) == 2L) wilcox.test(groups[[1]], groups[[2]], exact = FALSE)$p.value else kruskal.test(groups)$p.value
    }
    do.call(rbind, lapply(names(groups), function(group) {
        vals <- groups[[group]]
        data.frame(feature = metric, group = group, cases = length(vals), median = if (length(vals)) median(vals) else NA_real_,
                   mean = mean_finite(vals), test = if (length(groups) == 2L) "Wilcoxon rank-sum" else "Kruskal-Wallis", p = p)
    }))
})
if (!any(vapply(results, function(d) is.finite(d$p[[1]]), logical(1)))) stop("No feature has enough finite values in every group")
adjusted <- p.adjust(vapply(results, function(d) d$p[[1]], numeric(1)), method = "BH")
for (i in seq_along(results)) results[[i]]$p_bh <- adjusted[i]
write.csv(do.call(rbind, results), file.path(args[2], "statistics.csv"), row.names = FALSE, fileEncoding = "UTF-8")
write.csv(case, file.path(args[2], "case_features.csv"), row.names = FALSE, fileEncoding = "UTF-8")
selected <- metrics[which(is.finite(adjusted))[1]]
png(file.path(args[2], "group_plot.png"), width = 960, height = 600)
boxplot(split(case[[selected]], factor(case$group)), main = selected, xlab = "Group", ylab = "Case mean", col = "#84b9dc", names = paste0("G", seq_along(counts)))
legend("topright", legend = paste0("G", seq_along(counts), " (n=", as.integer(counts), ")"), bty = "n")
invisible(dev.off())
cat("Analysis finished with", nrow(case), "independent cases\n")
