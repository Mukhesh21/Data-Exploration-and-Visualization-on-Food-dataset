# ===== Required Libraries =====
library(readxl)
library(dplyr)
library(janitor)
library(ggplot2)
library(tidyr)
library(reshape2)

df <- NULL  # Global dataset


# ==============================================================
# FUNCTION: Load Dataset
# ==============================================================

load_dataset <- function() {
   path <- "C:\\Users\\gsbag\\Desktop\\Hari Mini-project\\food management system\\food dataset.xlsx"
   if (grepl("\\.csv$", path)) {
    df <<- read.csv(path) %>% clean_names()
  } else if (grepl("\\.xlsx$", path) || grepl("\\.xls$", path)) {
    df <<- read_excel(path) %>% clean_names()
  } else {
    cat("\nUnsupported file type!\n")
    return()
  }
  
  cat("\nData loaded successfully!\n")
}

# ============================
# DATA EXAMINATION MENU
# ============================
data_examination_menu <- function() {
  if (is.null(df)) { cat("\nLoad dataset first!\n"); return() }
  
  repeat {
    cat("\n--- Data Examination ---\n")
    cat("1. View head()\n")
    cat("2. Summary of all columns\n")
    cat("3. Column names\n")
    cat("4. Structure (glimpse)\n")
    cat("5. Back\n")
    cat("Select: ")
    
    choice <- as.integer(readline())
    
    if (choice == 1) print(head(df))
    else if (choice == 2) print(summary(df))
    else if (choice == 3) print(names(df))
    else if (choice == 4) print(glimpse(df))
    else if (choice == 5) break
    else cat("Invalid choice\n")
  }
}

# ============================
# VISUALIZATION MENU
# AUTOMATIC PLOTS (NO INPUT)
# ============================
plot_menu <- function() {
  if (is.null(df)) { cat("\nLoad dataset first!\n"); return() }
  
  repeat {
    cat("\n--- Data Visualization ---\n")
    cat("1. Histogram: Customer Rating\n")
    cat("2. Histogram: Hygiene Rating\n")
    cat("3. Density: Customer Rating by Cuisine\n")
    cat("4. Density: Meal Cost by Food Type\n")
    cat("5. Scatter: Meal Cost vs Rating\n")
    cat("6. Jitter: Years vs Hygiene Rating\n")
    cat("7. Boxplot: Penalty by Location\n")
    cat("8. Boxplot: Rating by Cuisine\n")
    cat("9. Violin: Employees by Improvement Flag\n")
    cat("10. Barplot: Establishment Type Count\n")
    cat("11. Stacked Bar: Rating Category by Cuisine\n")
    cat("12. Grouped Bar: Hygiene vs Food Safety\n")
    cat("13. Line: Avg Rating by Years\n")
    cat("14. Monthly Violations\n")
    cat("15. Correlation Heatmap\n")
    cat("16. Pie Chart: Food Type\n")
    cat("17. Donut: Licence Status\n")
    cat("18. Lollipop: Avg Penalty by Cuisine\n")
    cat("19. Dot Plot: Hygiene Rating\n")
    cat("20. Area Chart: Avg Meal Cost\n")
    cat("21. Back\n")
    cat("Select: ")
    
    c <- as.integer(readline())
    
    if (c == 1) {
      print(ggplot(df, aes(customer_rating)) +
        geom_histogram(binwidth = 0.5, fill = "skyblue", color = "black") +
        ggtitle("Histogram of Customer Rating"))
      
    } else if (c == 2) {
      print(ggplot(df, aes(hygiene_rating)) +
        geom_histogram(binwidth = 0.5, fill = "orange", color = "black") +
        ggtitle("Histogram of Hygiene Rating"))
      
    } else if (c == 3) {
      print(ggplot(df, aes(customer_rating, fill = cuisine)) +
        geom_density(alpha = 0.5) +
        ggtitle("Density: Customer Rating by Cuisine"))
      
    } else if (c == 4) {
      print(ggplot(df, aes(average_meal_cost, fill = food_type)) +
        geom_density(alpha = 0.5) +
        ggtitle("Density: Meal Cost by Food Type"))
      
    } else if (c == 5) {
      print(ggplot(df, aes(average_meal_cost, customer_rating)) +
        geom_point(color = "blue") +
        geom_smooth(method = "lm", se = FALSE, color = "red") +
        ggtitle("Scatter: Meal Cost vs Rating"))
      
    } else if (c == 6) {
      print(ggplot(df, aes(years_in_operation, hygiene_rating, color = licence_status)) +
        geom_jitter(width = 0.2, height = 0.2) +
        ggtitle("Years vs Hygiene Rating (Jitter)"))
      
    } else if (c == 7) {
      print(ggplot(df, aes(x = reorder(location, penalty_imposed), y = penalty_imposed)) +
        geom_boxplot(fill = "green") +
        coord_flip() +
        ggtitle("Penalty by Location"))
      
    } else if (c == 8) {
      print(ggplot(df, aes(cuisine, customer_rating)) +
        geom_boxplot(fill = "purple") +
        ggtitle("Rating by Cuisine"))
      
    } else if (c == 9) {
      if (!"needs_improvement_flag" %in% names(df)) {
        cat("\n⚠️ Column 'needs_improvement_flag' missing!\n")
      } else {
        print(ggplot(df, aes(as.factor(needs_improvement_flag),
                       number_of_employees,
                       fill = as.factor(needs_improvement_flag))) +
          geom_violin() +
          ggtitle("Violin: Employees by Improvement Flag"))
      }
      
    } else if (c == 10) {
     print(ggplot(df, aes(establishment_type)) +
        geom_bar(fill = "steelblue") +
        ggtitle("Count: Establishment Types"))
      
    } else if (c == 11) {
      if (!"rating_category" %in% names(df)) {
        cat("\n⚠️ Column 'rating_category' missing!\n")
      } else {
        print(ggplot(df, aes(cuisine, fill = rating_category)) +
          geom_bar(position = "fill") +
          ggtitle("Rating Category by Cuisine"))
      }
      
    } else if (c == 12) {
      df_long <- df %>% select(hygiene_rating, food_safety_rating, cuisine) %>%
        pivot_longer(cols = c(hygiene_rating, food_safety_rating),
                     names_to = "metric", values_to = "value")
      
      print(ggplot(df_long, aes(cuisine, value, fill = metric)) +
        geom_bar(stat = "identity", position = "dodge") +
        ggtitle("Hygiene vs Food Safety Rating"))
      
    } else if (c == 13) {
      df_yearly <- df %>% group_by(years_in_operation) %>%
        summarise(avg_rating = mean(customer_rating))
      
      print(ggplot(df_yearly, aes(years_in_operation, avg_rating)) +
        geom_line(color = "red", linewidth = 1) +
        ggtitle("Avg Rating by Years"))
      
    } else if (c == 14) {
      df_month <- df %>%
        mutate(month = format(as.Date(last_violation_date), "%Y-%m")) %>%
        count(month)
      
      print(ggplot(df_month, aes(month, n, group = 1)) +
        geom_line(linewidth = 1) +
        geom_point(size = 2) +
        ggtitle("Violations Per Month") +
        theme(axis.text.x = element_text(angle = 45, hjust = 1)))
      
    } else if (c == 15) {
      num_df <- df %>% select(where(is.numeric))
      corr <- round(cor(num_df, use = "pairwise.complete.obs"), 2)
      
      print(ggplot(melt(corr), aes(Var1, Var2, fill = value)) +
        geom_tile() +
        scale_fill_gradient2(low = "red", high = "green", mid = "white") +
        ggtitle("Correlation Heatmap") +
        theme(axis.text.x = element_text(angle = 45, hjust = 1)))
      
    } else if (c == 16) {
      df_pie <- df %>% count(food_type)
      
      print(ggplot(df_pie, aes("", n, fill = food_type)) +
        geom_bar(stat = "identity") +
        coord_polar("y") +
        ggtitle("Food Type Distribution"))
      
    } else if (c == 17) {
      df_donut <- df %>% count(licence_status)
      
      print(ggplot(df_donut, aes(x = 2, y = n, fill = licence_status)) +
        geom_col() +
        coord_polar(theta = "y") +
        xlim(0.5, 2.5) +
        ggtitle("Licence Status Donut Chart") +
        theme_void())
      
    } else if (c == 18) {
      df_pen <- df %>% group_by(cuisine) %>%
        summarise(avg_penalty = mean(penalty_imposed))
      
      print(ggplot(df_pen, aes(x = reorder(cuisine, avg_penalty), y = avg_penalty)) +
        geom_segment(aes(xend = cuisine, y = 0, yend = avg_penalty)) +
        geom_point(size = 4, color = "blue") +
        coord_flip() +
        ggtitle("Avg Penalty by Cuisine"))
      
    } else if (c == 19) {
      print(ggplot(df, aes(hygiene_rating, establishment_type)) +
        geom_point(color = "darkblue") +
        ggtitle("Hygiene Rating by Establishment Type"))
      
    } else if (c == 20) {
      df_cost <- df %>%
        group_by(years_in_operation) %>%
        summarise(avg_cost = mean(average_meal_cost))
      
     print(ggplot(df_cost, aes(years_in_operation, avg_cost)) +
        geom_area(fill = "lightblue") +
        ggtitle("Avg Meal Cost by Years"))
      
    } else if (c == 21) break
    else cat("Invalid choice\n")
  }
}

# ============================
# MAIN MENU
# ============================
repeat {
  cat("\n=== Data Explorer ===\n")
  cat("1. Load Dataset\n")
  cat("2. Examine Dataset\n")
  cat("3. Visualize Dataset\n")
  cat("4. Exit\n")
  cat("Select: ")
  
  main_choice <- as.integer(readline())
  
  if (main_choice == 1) load_dataset()
  else if (main_choice == 2) data_examination_menu()
  else if (main_choice == 3) plot_menu()
  else if (main_choice == 4) { cat("\nExiting...\n"); break }
  else cat(" Invalid choice\n")
}
