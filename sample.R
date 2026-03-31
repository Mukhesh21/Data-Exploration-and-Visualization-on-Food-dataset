# ===== Required Libraries =====
library(readxl)
library(dplyr)
library(janitor)
library(ggplot2)
library(tidyr)
library(reshape2)

df <- NULL  # Global dataset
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
load_dataset()
glimpse(df_raw)
head(df)
summary(df)

# P1 — Histogram of Customer Rating
ggplot(df, aes(customer_rating)) +
  geom_histogram(binwidth = 0.5, fill = "skyblue", color = "black") +
  ggtitle("P1: Histogram of Customer Rating")

# P2 — Histogram of Hygiene Rating
ggplot(df, aes(hygiene_rating)) +
  geom_histogram(binwidth = 0.5, fill = "orange", color = "black") +
  ggtitle("P2: Histogram of Hygiene Rating")

# P3 — Density Plot of Customer Rating by Cuisine
ggplot(df, aes(customer_rating, fill = cuisine)) +
  geom_density(alpha = 0.5) +
  ggtitle("P3: Density Plot of Customer Rating by Cuisine")

# P4 — Density Plot of Meal Cost by Food Type
ggplot(df, aes(average_meal_cost, fill = food_type)) +
  geom_density(alpha = 0.5) +
  ggtitle("P4: Density Plot of Meal Cost by Food Type")

# P5 — Scatter Plot: Rating vs Meal Cost
ggplot(df, aes(average_meal_cost, customer_rating)) +
  geom_point(color = "blue") +
  geom_smooth(method = "lm", se = FALSE, color = "red") +
  ggtitle("P5: Scatter Plot of Meal Cost vs Customer Rating")

# P6 — Scatter (Jitter): Years vs Hygiene Rating
ggplot(df, aes(years_in_operation, hygiene_rating, color = licence_status)) +
  geom_jitter(width = 0.2, height = 0.2) +
  ggtitle("P6: Years vs Hygiene Rating (Jitter)")

# P7 — Boxplot: Penalty by Location
ggplot(df, aes(x = reorder(location, penalty_imposed), y = penalty_imposed)) +
  geom_boxplot(fill = "green") +
  coord_flip() +
  ggtitle("P7: Penalty Distribution by Location")

# P8 — Boxplot: Rating by Cuisine
ggplot(df, aes(cuisine, customer_rating)) +
  geom_boxplot(fill = "purple") +
  ggtitle("P8: Customer Rating by Cuisine")

# P9 — Violin Plot: Employees by Improvement Flag
ggplot(df, aes(as.factor(needs_improvement_flag), number_of_employees, 
               fill = as.factor(needs_improvement_flag))) +
  geom_violin() +
  ggtitle("P9: Employees by Improvement Flag")

# P10 — Barplot: Count of Establishment Type
ggplot(df, aes(establishment_type)) +
  geom_bar(fill = "steelblue") +
  ggtitle("P10: Count of Establishment Types")

# P11 — Stacked Barplot: Rating Category by Cuisine
ggplot(df, aes(cuisine, fill = rating_category)) +
  geom_bar(position = "fill") +
  ylab("Proportion") +
  ggtitle("P11: Rating Category Proportion by Cuisine")

# P12 — Grouped Barplot: Hygiene vs Food Safety Rating
df_long <- df %>%
  select(hygiene_rating, food_safety_rating, cuisine) %>%
  pivot_longer(cols = c(hygiene_rating, food_safety_rating),
               names_to = "metric", values_to = "value")

ggplot(df_long, aes(cuisine, value, fill = metric)) +
  geom_bar(stat = "identity", position = "dodge") +
  ggtitle("P12: Hygiene vs Food Safety Rating by Cuisine")

# P13 — Line Plot: Avg Rating by Years of Operation
df_yearly <- df %>%
  group_by(years_in_operation) %>%
  summarise(avg_rating = mean(customer_rating, na.rm = TRUE))

ggplot(df_yearly, aes(years_in_operation, avg_rating)) +
  geom_line(color = "red", linewidth = 1) +
  ggtitle("P13: Avg Rating by Years of Operation") +
  theme_minimal()

# P14 — Time Series: Violations Per Month
df_month <- df %>%
  mutate(month = format(as.Date(last_violation_date), "%Y-%m")) %>%
  count(month)

ggplot(df_month, aes(month, n, group = 1)) +
  geom_line(linewidth = 1) +
  geom_point(size = 2) +
  ggtitle("P14: Violations Per Month") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))

# P15 — Correlation Heatmap
num_df <- df %>% select(where(is.numeric))
corr <- round(cor(num_df, use = "pairwise.complete.obs"), 2)

ggplot(melt(corr), aes(Var1, Var2, fill = value)) +
  geom_tile() +
  scale_fill_gradient2(low = "red", high = "green", mid = "white") +
  ggtitle("P15: Correlation Heatmap") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))

# P16 — Pie Chart: Food Type Distribution
df_pie <- df %>% count(food_type)
ggplot(df_pie, aes("", n, fill = food_type)) +
  geom_bar(stat = "identity") +
  coord_polar("y") +
  ggtitle("P16: Food Type Distribution")

# P17 — Donut Chart: Licence Status
df_donut <- df %>% count(licence_status)
ggplot(df_donut, aes(x = 2, y = n, fill = licence_status)) +
  geom_col() +
  coord_polar(theta = "y") +
  xlim(0.5, 2.5) +
  ggtitle("P17: Donut Chart of Licence Status") +
  theme_void() +
  theme(plot.title = element_text(hjust = 0.5))

# P18 — Lollipop Chart: Penalty per Cuisine
df_pen <- df %>%
  group_by(cuisine) %>%
  summarise(avg_penalty = mean(penalty_imposed))

ggplot(df_pen, aes(x = reorder(cuisine, avg_penalty), y = avg_penalty)) +
  geom_segment(aes(xend = cuisine, y = 0, yend = avg_penalty)) +
  geom_point(size = 4, color = "blue") +
  coord_flip() +
  ggtitle("P18: Avg Penalty by Cuisine (Lollipop)")

# P19 — Dot Plot: Hygiene Rating by Establishment Type
ggplot(df, aes(hygiene_rating, establishment_type)) +
  geom_point(color = "darkblue") +
  ggtitle("P19: Hygiene Rating by Establishment Type")

# P20 — Area Plot: Meal Cost Over Years
df_cost <- df %>% 
  group_by(years_in_operation) %>%
  summarise(avg_cost = mean(average_meal_cost))

ggplot(df_cost, aes(years_in_operation, avg_cost)) +
  geom_area(fill = "lightblue") +
  ggtitle("P20: Avg Meal Cost by Years in Operation")
