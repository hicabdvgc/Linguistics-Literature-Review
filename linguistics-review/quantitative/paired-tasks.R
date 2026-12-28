# Two related task estimates per independent study. Run with Rscript --vanilla.
# Both estimates must already be on one common additive scale and in one direction.
args <- commandArgs(trailingOnly=TRUE)
if (length(args)!=2) stop("Usage: Rscript --vanilla paired-tasks.R INPUT.csv NEW_DIRECTORY")
for(pkg in c("metafor","clubSandwich")) {
    if(!requireNamespace(pkg, quietly=TRUE)) stop(paste("Missing package",pkg))
}
if(file.exists(args[2])) stop("Choose a fresh output directory")
x <- read.csv(args[1],fileEncoding="UTF-8-BOM",colClasses="character",check.names=FALSE,
              stringsAsFactors=FALSE,na.strings=c("", "NA"))
values <- c("y_a","var_a","y_b","var_b","cov_ab")
meta <- c("model","study","sample","report_a","finding_a","locator_a","report_b","finding_b",
          "locator_b","task_a","task_b","unit","covariance_source")
if(anyDuplicated(names(x)) || !setequal(names(x),c(meta,values))) stop("Check the study and covariance columns")
for(k in meta) {
    if(anyNA(x[[k]]) || any(!nzchar(trimws(x[[k]])))) stop(paste("Missing",k))
    x[[k]] <- trimws(x[[k]])
}
for(k in values) {
    x[[k]] <- as.numeric(x[[k]])
    if(any(!is.finite(x[[k]]))) stop(paste("Missing or invalid",k))
}
for(k in c("task_a","task_b","unit","model")) {
    if(length(unique(x[[k]]))!=1L) stop(paste("Inconsistent",k))
}
if(any(x$task_a==x$task_b)) stop("Distinguish the two tasks")
if(anyDuplicated(tolower(x$study)) || anyDuplicated(tolower(x$sample)) ||
   anyDuplicated(tolower(c(x$finding_a,x$finding_b)))) stop("Repeated study, sample or finding")
if(any(x$var_a<=0 | x$var_b<=0 | abs(x$cov_ab)>=sqrt(x$var_a*x$var_b))) {
    stop("Each sampling covariance block must be positive definite")
}
g <- nrow(x)
if(g<3L) stop("Insufficient independent clusters for this model")
idx <- seq_len(g)
d <- data.frame(study=rep(x$study,each=2), second=rep(0:1,g),
                y=as.vector(rbind(x$y_a,x$y_b)))
V <- matrix(0,2*g,2*g)
for(i in idx) {
    j <- c(2*i-1,2*i)
    V[j,j] <- matrix(c(x$var_a[i],x$cov_ab[i],x$cov_ab[i],x$var_b[i]),2,2)
}
# This working model allows a common study shift across the tasks.
# Use a different random structure if the question calls for task-specific heterogeneity.
fit <- metafor::rma.mv(yi=y, V=V, mods=~second, random=~1|study, data=d, method="REML")
test <- clubSandwich::coef_test(fit,vcov="CR2",cluster=d$study,test="Satterthwaite")
crit <- qt(.975,test$df_Satt)
result <- data.frame(model=x$model[1],term=c("A","B minus A"),estimate=test$beta,
                     se_CR2=test$SE,df=test$df_Satt,low=test$beta-crit*test$SE,
                     high=test$beta+crit*test$SE,p=test$p_Satt,studies=g,effects=2*g,
                     unit=x$unit[1],study_variance=fit$sigma2[1])
if(!all(is.finite(as.matrix(result[c("estimate","se_CR2","df","low","high","p","study_variance")]))))
    stop("Non-finite output. Inspect the model and data.")
if(any(test$df_Satt<4)) warning("Very low effective degrees of freedom. Treat these intervals as unstable.")
# A second model estimates the contrast directly after reducing each pair to a difference.
delta <- x$y_b - x$y_a
var_delta <- x$var_a + x$var_b - 2*x$cov_ab
direct <- metafor::rma.uni(yi=delta, vi=var_delta, method="PM", test="adhoc",
                           control=list(tol=1e-11,maxiter=500))
check <- data.frame(parent=x$model[1],term="B minus A",method="Paired contrast, PM, modified HK",
                    estimate=as.numeric(direct$b),low=direct$ci.lb,high=direct$ci.ub,studies=g,
                    effects=g,unit=x$unit[1],difference_variance=direct$tau2)
if(!dir.create(args[2],recursive=TRUE)) stop("Cannot create directory")
save <- function(name, obj) write.csv(obj,file.path(args[2],name),row.names=FALSE,fileEncoding="UTF-8")
save("coefficients.csv",result)
save("paired-check.csv",check)
save("study-differences.csv",cbind(x,delta=delta,var_delta=var_delta))
info <- c(paste("A =",x$task_a[1]),paste("B =",x$task_b[1]),
          "B minus A is the within-study contrast. Check its interval and effective degrees of freedom.",
          "The random intercept variance describes common shifts. The direct fit estimates variance of differences.",
          paste("Input MD5",unname(tools::md5sum(args[1]))),R.version.string,
          vapply(c("metafor","clubSandwich","Matrix","sandwich"),
                 function(k) paste(k,as.character(utils::packageVersion(k))),""))
writeLines(info,file.path(args[2],"run.txt"))
print(result)
print(check)
