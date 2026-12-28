# Independent numerical check for an exported run. Requires R, metafor and jsonlite.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("Usage: Rscript --vanilla independent.R OUTPUT_DIR")
if (!requireNamespace("metafor", quietly=TRUE) || !requireNamespace("jsonlite", quietly=TRUE))
    stop("Install metafor and jsonlite in the test library")
data <- jsonlite::fromJSON(file.path(args[1], "results.json"), simplifyVector=FALSE)
close_to <- function(a, b, label) {
    if (length(a) != 1L || length(b) != 1L || !is.finite(a) || !is.finite(b) ||
        abs(a-b) > 1e-8 + 2e-6 * max(abs(a), abs(b))) {
        stop(paste(label, "disagrees:", a, b))
    }
}
convert <- function(e) {
    x <- lapply(e$fields, function(name) as.numeric(e$raw[[name]]))
    a <- x$n_a
    b <- x$n_b
    kind <- e$method
    if (kind == "pearson") {
        z <- metafor::escalc(measure="ZCOR", ri=x$r, ni=x$n)
        y <- z$yi
        v <- z$vi
    } else if (kind %in% c("odds","risk")) {
        z <- metafor::escalc(measure=if(kind=="odds") "OR" else "RR",
                             ai=x$events_a, bi=a-x$events_a, ci=x$events_b, di=b-x$events_b)
        y <- z$yi
        v <- z$vi
    } else if (kind %in% c("independent","hedges")) {
        z <- metafor::escalc(measure=if(kind=="independent") "MD" else "SMD",
                             m1i=x$mean_a, sd1i=x$sd_a, n1i=a, m2i=x$mean_b,
                             sd2i=x$sd_b, n2i=b, correct=FALSE)
        y <- z$yi
        v <- z$vi
        if (kind == "hedges") {
            # The helper uses the statsmodels small-sample approximation and variance.
            y <- y * (1-3/(4*(a+b-2)-1))
            v <- 1/a + 1/b + y^2/(2*(a+b-3.94))
        }
    } else if (kind %in% c("paired","paired_r","paired_assumed")) {
        y <- x$mean_a-x$mean_b
        if (kind=="paired") {
            v <- x$sd_diff^2/x$n
        } else {
            rho <- if(kind=="paired_r") x$r else as.numeric(e$assumed_r)
            v <- (x$sd_a^2+x$sd_b^2-2*rho*x$sd_a*x$sd_b)/x$n
        }
    } else if (kind %in% c("reported","reported_var")) {
        y <- x$estimate
        v <- if(kind=="reported") x$se^2 else x$variance
    } else stop("Unknown method")
    y <- y*e$sign*e$factor
    v <- v*e$factor^2
    close_to(y,e$yi,paste(e$id,"effect"))
    close_to(v,e$vi,paste(e$id,"variance"))
    c(y,v)
}
check_model <- function(m, effects, reported, label, full) {
    z <- vapply(effects, convert, numeric(2))
    pm <- m$method=="pm"
    test <- if (m$interval=="z") "z" else "adhoc"
    fit <- metafor::rma.uni(yi=z[1,],vi=z[2,],method=if(pm) "PM" else "EE",test=test,
                             control=list(tol=1e-11,maxiter=500))
    mu <- unname(as.numeric(fit$b))
    adjust <- switch(m$metric, r=tanh, log_rr=exp, log_or=exp, identity)
    i2 <- if(fit$QE>0) max(0, 1-(fit$k-1)/fit$QE)*100 else 0
    values <- list(mu=mu, se=fit$se, k=fit$k, p=fit$pval, q=fit$QE, q_p=fit$QEp, i2=i2,
                   estimate=adjust(mu), low=adjust(fit$ci.lb), high=adjust(fit$ci.ub))
    if(pm) values$tau2 <- fit$tau2
    if (!is.null(reported$pred_low)) {
        half <- qt(.975,fit$k-1)*sqrt(fit$se^2+fit$tau2)
        values$pred_low <- adjust(mu-half)
        values$pred_high <- adjust(mu+half)
    }
    for (field in names(values)) close_to(values[[field]], reported[[field]], paste(label,field))
    if(full) {
        wt <- stats::weights(fit)/100
        for(i in seq_along(effects)) close_to(wt[i], effects[[i]]$weight, paste(label,"weight",i))
    }
}
cat(R.version.string, " | metafor ", as.character(utils::packageVersion("metafor")),
    " | jsonlite ", as.character(utils::packageVersion("jsonlite")), "\n",sep="")
if(!length(data$models)) cat("No numerical models to check.\n")
for (m in data$models) {
    check_model(m, m$rows, m$result, m$id, TRUE)
    groups <- unique(vapply(m$rows, function(e) e$study, ""))
    total <- 0
    for(g in groups) {
        subset <- Filter(function(e) e$study != g, m$rows)
        if(length(subset)<2) next
        test <- Filter(function(o) o$removed == g, m$influence)
        stopifnot(length(test)==1, identical(unname(vapply(subset, function(s) s$id, "")),unlist(test[[1]]$kept)))
        check_model(m, subset, test[[1]], paste(m$id,"without",g), FALSE)
        total <- total+1
    }
    stopifnot(total==length(m$influence))
    cat(sprintf("%s  %d effects  %d study omissions  OK\n",m$id,length(m$rows),total))
}
