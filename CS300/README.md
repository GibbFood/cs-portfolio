# CS 300: ABCU course planner

[Project One: Runtime and memory analysis](CS300_ProjectOne_Analysis.docx) · [Project Two: C++ advising program](ProjectTwo.cpp)

### What problem was I solving?

An ABC University advisor needs two different views of the same catalog. When planning a semester, the advisor needs an alphabetical-by-course-number list that includes the math requirements. When a student asks about one course, the advisor needs its title and the courses that must come first. In Project One I compared ways to store those records; in Project Two I built a command-line program that answers both questions from one CSV file.

### How did I approach the problem?

I compared a vector, a hash table, and a binary search tree by asking what happens each time an advisor requests the full list. A hash table makes individual lookups fast on average, but it does not keep course numbers in order. I chose a binary search tree keyed by course number: visiting the left subtree, the current course, and then the right subtree prints all n courses in order in O(n) time without a separate sort. The tradeoff is that my tree is not balanced. A lookup follows one path, which can grow to n nodes if the file is already sorted.

### How did I overcome roadblocks?

A prerequisite can appear before its own record in the input. Checking it immediately would reject a valid catalog just because of the order of the lines. I separated loading from validation: first build a temporary tree, then check each prerequisite against the complete tree. I also distinguished an empty optional prerequisite field from a missing course title. If a reload fails, the advisor can still use the previous catalog.

### How has this changed how I design software?

I now start with examples of what the user needs to see before I choose a container or design a menu. For this project, a catalog entered out of order tests whether the list really is sorted, while a course with two prerequisites tests whether a lookup provides enough information to advise a student. Those examples give me a way to check my design independently of how I implement it.

### How has this changed how I write maintainable programs?

I kept file parsing, tree operations, and display separate. For example, the menu calls the course lookup instead of comparing keys or following child pointers itself. If I later replace the tree with a balanced one, the advisor should not have to learn a new menu. I use comments for decisions that are easy to undo by mistake, such as why prerequisite validation must wait until the whole file has been read.

### Try the program

Compile with `c++ -std=c++17 ProjectTwo.cpp -o adviser` and run `./adviser`. Choose **1** and enter the path to a headerless CSV file. For example:

```csv
CSCI200,Data Structures,CSCI101
CSCI101,Introduction to Programming
```

Option **2** lists CSCI101 before CSCI200. Option **3** followed by `csci200` displays Data Structures and its prerequisite, CSCI101, Introduction to Programming. Option **9** exits.
