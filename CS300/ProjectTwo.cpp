// Tin Nguyen - CS 300 Project Two
// ABCU advising program using the binary search tree recommended in Project One.
// Build: g++ -std=c++17 -Wall -Wextra -Wpedantic ProjectTwo.cpp -o course_planner
// Uses only standard library headers; no external CSV parser is required.

#include <algorithm>
#include <cctype>
#include <fstream>
#include <functional>
#include <iostream>
#include <memory>
#include <stack>
#include <string>
#include <utility>
#include <vector>

struct Course {
    std::string number;
    std::string title;
    std::vector<std::string> prerequisites;
};

std::string trim(const std::string& text) {
    const auto first = text.find_first_not_of(" \t\r\n");
    if (first == std::string::npos) {
        return "";
    }
    const auto last = text.find_last_not_of(" \t\r\n");
    return text.substr(first, last - first + 1);
}

std::string normalizeNumber(const std::string& text) {
    std::string number = trim(text);
    std::transform(number.begin(), number.end(), number.begin(),
                   [](unsigned char character) {
                       return static_cast<char>(std::toupper(character));
                   });
    return number;
}

class CourseTree {
private:
    struct Node {
        Course course;
        std::unique_ptr<Node> left;
        std::unique_ptr<Node> right;

        explicit Node(Course value) : course(std::move(value)) {}
    };

    std::unique_ptr<Node> root;
    std::size_t courseCount = 0;

public:
    CourseTree() = default;
    CourseTree(const CourseTree&) = delete;
    CourseTree& operator=(const CourseTree&) = delete;

    CourseTree(CourseTree&& other) noexcept
        : root(std::move(other.root)), courseCount(other.courseCount) {
        other.courseCount = 0;
    }

    CourseTree& operator=(CourseTree&& other) noexcept {
        if (this != &other) {
            clear();
            root = std::move(other.root);
            courseCount = other.courseCount;
            other.courseCount = 0;
        }
        return *this;
    }

    ~CourseTree() {
        clear();
    }

    void clear() noexcept {
        // Rotate left children upward before deleting nodes. This avoids recursive
        // destruction (and stack overflow) if sorted input creates a skewed tree.
        while (root) {
            if (root->left) {
                auto leftChild = std::move(root->left);
                root->left = std::move(leftChild->right);
                leftChild->right = std::move(root);
                root = std::move(leftChild);
            } else {
                auto oldRoot = std::move(root);
                root = std::move(oldRoot->right);
            }
        }
        courseCount = 0;
    }

    std::size_t size() const {
        return courseCount;
    }

    bool insert(Course course) {
        auto* link = &root;
        while (*link) {
            if (course.number == (*link)->course.number) {
                return false;
            }
            link = course.number < (*link)->course.number
                ? &(*link)->left : &(*link)->right;
        }
        *link = std::make_unique<Node>(std::move(course));
        ++courseCount;
        return true;
    }

    const Course* find(const std::string& number) const {
        const Node* current = root.get();
        while (current) {
            if (number == current->course.number) {
                return &current->course;
            }
            current = number < current->course.number
                ? current->left.get() : current->right.get();
        }
        return nullptr;
    }

    bool forEachInOrder(const std::function<bool(const Course&)>& visitor) const {
        std::stack<const Node*> pending;
        const Node* current = root.get();
        while (current || !pending.empty()) {
            while (current) {
                pending.push(current);
                current = current->left.get();
            }
            current = pending.top();
            pending.pop();
            if (!visitor(current->course)) {
                return false;
            }
            current = current->right.get();
        }
        return true;
    }
};

bool parseCsvLine(const std::string& line, std::vector<std::string>& fields,
                  std::string& error) {
    enum class State { Start, Unquoted, Quoted, AfterQuote };
    State state = State::Start;
    std::string field;
    fields.clear();

    for (std::size_t index = 0; index < line.size(); ++index) {
        const char character = line[index];
        if (state == State::Quoted) {
            if (character == '"') {
                if (index + 1 < line.size() && line[index + 1] == '"') {
                    field += '"';
                    ++index;
                } else {
                    state = State::AfterQuote;
                }
            } else {
                field += character;
            }
        } else if (character == ',') {
            fields.push_back(trim(field));
            field.clear();
            state = State::Start;
        } else if (state == State::AfterQuote) {
            if (!std::isspace(static_cast<unsigned char>(character))) {
                error = "Unexpected character after a closing quote.";
                return false;
            }
        } else if (character == '"') {
            if (state != State::Start) {
                error = "A quote must start a CSV field.";
                return false;
            }
            field.clear();
            state = State::Quoted;
        } else {
            field += character;
            if (!std::isspace(static_cast<unsigned char>(character))) {
                state = State::Unquoted;
            }
        }
    }
    if (state == State::Quoted) {
        error = "Unclosed quoted field; each course must occupy one line.";
        return false;
    }
    fields.push_back(trim(field));  // Preserve trailing empty prerequisite columns.
    return true;
}

bool loadCourses(const std::string& fileName, CourseTree& courses, std::string& error) {
    std::ifstream file(fileName);
    if (!file.is_open()) {
        error = "Could not open file: " + fileName;
        return false;
    }

    // Do not replace the active curriculum until the entire new file is valid.
    CourseTree pending;
    std::string line;
    std::size_t lineNumber = 0;
    while (std::getline(file, line)) {
        ++lineNumber;
        if (lineNumber == 1 && line.compare(0, 3, "\xEF\xBB\xBF") == 0) {
            line.erase(0, 3);  // Accept an optional UTF-8 byte-order mark.
        }
        std::vector<std::string> fields;
        std::string parseError;
        if (!parseCsvLine(line, fields, parseError)) {
            error = "Line " + std::to_string(lineNumber) + ": " + parseError;
            return false;
        }
        if (fields.size() < 2 || fields[0].empty() || fields[1].empty()) {
            error = "Line " + std::to_string(lineNumber)
                + ": a course number and title are required.";
            return false;
        }

        Course course;
        course.number = normalizeNumber(fields[0]);
        course.title = fields[1];
        for (std::size_t index = 2; index < fields.size(); ++index) {
            // The supplied file pads unused prerequisite columns with commas.
            if (!fields[index].empty()) {
                course.prerequisites.push_back(normalizeNumber(fields[index]));
            }
        }
        const std::string number = course.number;
        if (!pending.insert(std::move(course))) {
            error = "Line " + std::to_string(lineNumber)
                + ": duplicate course number " + number + ".";
            return false;
        }
    }
    if (file.bad()) {
        error = "An error occurred while reading the file.";
        return false;
    }
    if (pending.size() == 0) {
        error = "The file contains no courses.";
        return false;
    }

    // Validate after insertion so prerequisites may be defined on later lines.
    const bool valid = pending.forEachInOrder([&](const Course& course) {
        for (const auto& prerequisite : course.prerequisites) {
            if (!pending.find(prerequisite)) {
                error = course.number + " references missing prerequisite "
                    + prerequisite + ".";
                return false;
            }
        }
        return true;
    });
    if (!valid) {
        return false;
    }
    courses = std::move(pending);
    return true;
}

void printCourseList(const CourseTree& courses) {
    std::cout << "\nHere is a sample schedule:\n\n";
    // In-order traversal is alphanumeric; no separate sorting algorithm is needed.
    courses.forEachInOrder([](const Course& course) {
        std::cout << course.number << ", " << course.title << '\n';
        return true;
    });
}

void printCourse(const CourseTree& courses, const std::string& requestedNumber) {
    const std::string number = normalizeNumber(requestedNumber);
    const Course* course = courses.find(number);
    if (!course) {
        std::cout << "Course not found: " << number << '\n';
        return;
    }

    std::cout << '\n' << course->number << ", " << course->title << '\n';
    std::cout << "Prerequisites: ";
    if (course->prerequisites.empty()) {
        std::cout << "None\n";
        return;
    }
    for (std::size_t index = 0; index < course->prerequisites.size(); ++index) {
        if (index != 0) {
            std::cout << ", ";
        }
        std::cout << course->prerequisites[index];
    }
    std::cout << '\n';
    for (const auto& prerequisiteNumber : course->prerequisites) {
        const Course* prerequisite = courses.find(prerequisiteNumber);
        // The loader guarantees that every prerequisite resolves to a course.
        if (prerequisite) {
            std::cout << "  " << prerequisite->number << ", "
                      << prerequisite->title << '\n';
        }
    }
}

void printMenu() {
    std::cout << "\n1. Load Data Structure.\n"
              << "2. Print Course List.\n"
              << "3. Print Course.\n"
              << "9. Exit\n\n"
              << "What would you like to do? ";
}

int main() {
    CourseTree courses;
    std::cout << "Welcome to the course planner.\n";
    std::string choice;
    while (true) {
        printMenu();
        if (!std::getline(std::cin, choice)) {
            break;
        }
        choice = trim(choice);
        if (choice == "9") {
            break;
        }
        if (choice == "1") {
            std::cout << "Enter the course data file name: ";
            std::string fileName;
            if (!std::getline(std::cin, fileName)) {
                break;
            }
            fileName = trim(fileName);
            if (fileName.size() >= 2 && fileName.front() == '"' && fileName.back() == '"') {
                fileName = fileName.substr(1, fileName.size() - 2);
            }
            std::string error;
            if (loadCourses(fileName, courses, error)) {
                std::cout << "Loaded " << courses.size() << " courses.\n";
            } else {
                std::cout << "Unable to load courses. " << error
                          << "\nPreviously loaded data, if any, was kept.\n";
            }
        } else if (choice == "2" || choice == "3") {
            if (courses.size() == 0) {
                std::cout << "Please load course data using option 1 first.\n";
                continue;
            }
            if (choice == "2") {
                printCourseList(courses);
            } else {
                std::cout << "What course do you want to know about? ";
                std::string number;
                if (!std::getline(std::cin, number)) {
                    break;
                }
                printCourse(courses, number);
            }
        } else {
            std::cout << (choice.empty() ? "Empty input" : choice)
                      << " is not a valid option.\n";
        }
    }
    std::cout << "\nThank you for using the course planner!\n";
    return 0;
}
