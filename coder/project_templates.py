"""
Project Templates for JarvisCoder
This file contains all project templates and detection functions.
Templates are used to generate consistent, high-quality projects for common project types.
"""

# Common project templates - avoids LLM planning failures for known project types
PROJECT_TEMPLATES = {
    ("calculator", "python"): {
        "project_name": "Calculator",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {
                "path": "main.py",
                "purpose": "A fully working Tkinter GUI calculator with buttons 0-9, operators +, -, *, /, equals =, clear C, and a display screen. Use grid layout. Operations must work correctly."
            }
        ]
    },
    ("calculator", "html"): {
        "project_name": "Calculator",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {
                "path": "index.html",
                "purpose": "A complete single-file HTML calculator. Include inline CSS for a modern dark-theme grid layout with buttons for 0-9, operators +, -, *, /, =, C, and a display. Include inline JavaScript for all calculation logic. IMPORTANT JavaScript rules: 1) Use 'let' for all variables (expression, displayValue, etc) - never 'const' for variables that change. 2) Each function must have a unique name - no duplicate function names. 3) Use these exact function names: appendNumber(value), setOperator(op), calculateResult(), clearDisplay(). 4) Do not use 'press' as a function name. 5) All functions must be defined once. Must be fully functional."
            }
        ]
    },
    ("todo", "python"): {
        "project_name": "TodoApp",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter GUI todo list app with add, delete, mark complete functionality and a listbox to show tasks"}
        ]
    },
    ("todo", "html"): {
        "project_name": "TodoApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML todo app with inline CSS styling and JavaScript. Features: add task, delete task, mark complete, task counter. No external dependencies."}
        ]
    },
    ("quiz", "python"): {
        "project_name": "QuizApp",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter quiz app with multiple choice questions, score tracking, next/previous navigation"}
        ]
    },
    ("quiz", "html"): {
        "project_name": "QuizApp",
        "tech_stack": ["html"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML quiz with inline CSS and JS. Multiple choice questions, score tracking, show result at end."}
        ]
    },
    ("weather", "python"): {
        "project_name": "WeatherApp",
        "tech_stack": ["python", "tkinter", "requests"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter weather app that uses OpenWeatherMap free API to show temperature, humidity, description for a city entered by user"}
        ]
    },
    ("snake", "python"): {
        "project_name": "SnakeGame",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Snake game using Tkinter Canvas. Arrow key controls, food spawning, score display, game over detection."}
        ]
    },
    ("snake", "flutter"): {
        "project_name": "SnakeGame",
        "tech_stack": ["flutter", "dart"],
        "files_to_create": [
            {"path": "pubspec.yaml", "purpose": "Flutter project configuration with dependencies. Include flutter SDK, material design, and any game-specific dependencies like flutter/services for vibration."},
            {"path": "lib/main.dart", "purpose": "Main Flutter app entry point. Set up MaterialApp with game theme, configure app for full-screen gameplay, initialize game controller."},
            {"path": "lib/screens/game_screen.dart", "purpose": "Main game screen widget. Contains game board canvas, score display, game controls, and game-over dialog. Use CustomPaint for rendering. Import: import 'dart:async'; import '../models/snake.dart'; import '../models/food.dart'; import '../models/game_state.dart'; import '../widgets/game_board.dart';"},
            {"path": "lib/models/snake.dart", "purpose": "Snake game model class. Manage snake position, direction, movement logic, collision detection, and growth mechanics."},
            {"path": "lib/models/food.dart", "purpose": "Food model class. Manage food position, random generation, and collision detection with snake."},
            {"path": "lib/models/game_state.dart", "purpose": "Game state management. Track score, game status (playing/paused/game over), speed level, and game settings."},
            {"path": "lib/widgets/game_board.dart", "purpose": "Custom widget for game board rendering. Use CustomPainter to draw grid, snake, food, and boundaries."},
            {"path": "lib/widgets/game_controls.dart", "purpose": "Game controls widget. Include directional buttons, pause/resume button, and restart functionality for mobile devices."},
            {"path": "android/app/src/main/AndroidManifest.xml", "purpose": "Android manifest configuration for full-screen gameplay and landscape orientation."},
            {"path": "ios/Runner/Info.plist", "purpose": "iOS configuration for full-screen gameplay and landscape orientation."},
            {"path": "README.md", "purpose": "Flutter snake game documentation with setup instructions, controls guide, and customization tips."}
        ]
    },
    ("login", "python"): {
        "project_name": "LoginApp",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter login form with username and password fields, login button, basic validation, success/error messages"}
        ]
    },
    ("login", "html"): {
        "project_name": "LoginApp",
        "tech_stack": ["html"],
        "files_to_create": [
            {"path": "index.html", "purpose": "HTML login page with inline CSS styling and JS validation. Username and password fields, login button, error message display."}
        ]
    },
    ("portfolio", "html"): {
        "project_name": "Portfolio",
        "tech_stack": ["html", "css"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Professional HTML portfolio with inline CSS. Sections: hero, about, skills, projects, contact. Responsive design."}
        ]
    },
    ("ecommerce", "html"): {
        "project_name": "EcommerceWebsite",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {
                "path": "index.html",
                "purpose": "Main HTML file for e-commerce website. Include semantic HTML5 structure, link to external CSS and JS files. Sections: header with navigation, hero section, product grid, shopping cart sidebar, footer. Use proper HTML tags and accessibility attributes."
            },
            {
                "path": "css/style.css",
                "purpose": "Modern CSS styling for e-commerce website. Include responsive design, flexbox/grid layouts, product card styles, shopping cart styles, animations, hover effects. Use CSS variables for colors. Mobile-first responsive design."
            },
            {
                "path": "js/main.js",
                "purpose": "JavaScript functionality for e-commerce website. Include product management, shopping cart logic, search functionality, category filtering, local storage for cart persistence, DOM manipulation. Use 'let' for variables, unique function names: addToCart(productId), removeFromCart(productId), updateCartDisplay(), searchProducts(query), filterProducts(category), loadProducts()."
            },
            {
                "path": "js/products.js",
                "purpose": "Product data and management. Include product catalog with sample products, product categories, pricing, product images URLs. Export products array and helper functions."
            },
            {
                "path": "assets/images/hero-bg.jpg",
                "purpose": "Hero section background image placeholder"
            },
            {
                "path": "README.md",
                "purpose": "Project documentation with setup instructions, features list, file structure explanation, and deployment guidelines."
            }
        ]
    },
    # Blog Templates
    ("blog", "html"): {
        "project_name": "BlogWebsite",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Main HTML file for blog website. Include semantic HTML5 structure, header with navigation, main content area for posts, sidebar for categories, footer. Link to external CSS and JS files."},
            {"path": "css/style.css", "purpose": "Modern CSS styling for blog website. Include responsive design, typography, post card styles, navigation styling, sidebar layout, comment section styles. Use CSS variables for colors and fonts."},
            {"path": "js/main.js", "purpose": "JavaScript functionality for blog website. Include post management, search functionality, category filtering, comment system, local storage for preferences. Use 'let' for variables, unique function names: searchPosts(query), filterByCategory(category), loadPost(postId), addComment(postId, text)."},
            {"path": "js/posts.js", "purpose": "Blog posts data and management. Include sample blog posts array with titles, content, categories, dates, author information. Export posts array and helper functions."},
            {"path": "assets/images/blog-banner.jpg", "purpose": "Blog header banner image placeholder"},
            {"path": "README.md", "purpose": "Blog website documentation with setup instructions, features list, customization guide, and deployment tips."}
        ]
    },
    ("blog", "python"): {
        "project_name": "BlogApp",
        "tech_stack": ["python", "flask"],
        "files_to_create": [
            {"path": "app.py", "purpose": "Flask blog application with routes for home, post detail, create post, edit post, delete post. Use SQLite for database. Include basic authentication."},
            {"path": "templates/index.html", "purpose": "Home page template showing all blog posts"},
            {"path": "templates/post.html", "purpose": "Single blog post template"},
            {"path": "templates/create.html", "purpose": "Create new post form template"}
        ]
    },
    # Chat Templates
    ("chat", "html"): {
        "project_name": "ChatApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Main HTML file for chat application. Include semantic HTML5 structure, chat header, message display area, input section with send button, user list sidebar. Link to external CSS and JS files."},
            {"path": "css/style.css", "purpose": "Modern CSS styling for chat application. Include message bubble styles, input area styling, user list styles, online/offline indicators, responsive design. Use CSS animations for new messages."},
            {"path": "js/main.js", "purpose": "JavaScript functionality for chat application. Include message sending/receiving, user management, timestamp formatting, message history, local storage for messages. Use 'let' for variables, unique function names: sendMessage(), displayMessage(text, user), clearInput(), loadMessageHistory(), setUser(name)."},
            {"path": "js/users.js", "purpose": "User data and management for chat application. Include sample users array with names, online status, avatar URLs. Export users array and helper functions."},
            {"path": "assets/images/user-avatar.jpg", "purpose": "Default user avatar image placeholder"},
            {"path": "README.md", "purpose": "Chat application documentation with setup instructions, features list, customization guide, and deployment tips."}
        ]
    },
    ("chat", "python"): {
        "project_name": "ChatApp",
        "tech_stack": ["python", "tkinter", "socket"],
        "files_to_create": [
            {"path": "client.py", "purpose": "Tkinter chat client with GUI. Features: connect to server, send/receive messages, display chat history, user name input."},
            {"path": "server.py", "purpose": "Socket-based chat server. Handle multiple clients, broadcast messages to all connected clients."}
        ]
    },
    # Game Templates
    ("game", "python"): {
        "project_name": "GameApp",
        "tech_stack": ["python", "pygame"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Pygame game with player movement, score tracking, game over screen, restart functionality. Simple but complete game loop."}
        ]
    },
    ("game", "html"): {
        "project_name": "GameApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML game with canvas. Features: player movement, score display, game over detection, restart button. Use 'let' for variables, unique function names: startGame(), updateGame(), drawGame(), gameOver()."}
        ]
    },
    # Clock/Timer Templates
    ("clock", "html"): {
        "project_name": "ClockApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML digital clock with inline CSS and JS. Features: current time display, date display, 12/24 hour toggle, analog clock face. Use 'let' for variables, unique function names: updateTime(), toggleFormat(), drawClock()."}
        ]
    },
    ("timer", "html"): {
        "project_name": "TimerApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML countdown timer with inline CSS and JS. Features: set time input, start/pause/reset buttons, visual progress bar, alarm sound. Use 'let' for variables, unique function names: startTimer(), pauseTimer(), resetTimer(), updateDisplay()."}
        ]
    },
    # Notes Templates
    ("notes", "python"): {
        "project_name": "NotesApp",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter notes app with add, edit, delete notes functionality. Save notes to file, search notes, categorize notes with tags."}
        ]
    },
    ("notes", "html"): {
        "project_name": "NotesApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML notes app with inline CSS and JS. Features: add note, edit note, delete note, search notes, local storage persistence. Use 'let' for variables, unique function names: addNote(), editNote(id), deleteNote(id), searchNotes(query), saveToStorage()."}
        ]
    },
    # Music Player Templates
    ("music", "html"): {
        "project_name": "MusicPlayer",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML music player with inline CSS and JS. Features: play/pause, next/previous, volume control, progress bar, playlist display. Use 'let' for variables, unique function names: playTrack(id), pauseTrack(), nextTrack(), previousTrack(), setVolume(level), updateProgress()."}
        ]
    },
    # Drawing/Paint Templates
    ("paint", "html"): {
        "project_name": "PaintApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML paint app with canvas. Features: brush tool, color picker, brush size, clear canvas, save image. Use 'let' for variables, unique function names: startDrawing(e), draw(e), stopDrawing(), setColor(color), setSize(size), clearCanvas(), saveImage()."}
        ]
    },
    ("drawing", "python"): {
        "project_name": "DrawingApp",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter drawing app with canvas. Features: freehand drawing, color selection, brush size, clear canvas, save drawing."}
        ]
    },
    # Weather Templates
    ("weather", "html"): {
        "project_name": "WeatherApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML weather app with inline CSS and JS. Features: city search, current temperature, humidity, wind speed, weather icon, 5-day forecast. Use OpenWeatherMap API. Use 'let' for variables, unique function names: searchCity(city), displayWeather(data), displayForecast(data)."}
        ]
    },
    # Data Analysis Templates
    ("dashboard", "html"): {
        "project_name": "DashboardApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML dashboard with inline CSS and JS. Features: data cards, charts (using simple CSS/SVG), data tables, filters, responsive layout. Use 'let' for variables, unique function names: loadData(), renderCharts(), filterData(), updateDashboard()."}
        ]
    },
    ("dashboard", "python"): {
        "project_name": "DashboardApp",
        "tech_stack": ["python", "streamlit"],
        "files_to_create": [
            {"path": "app.py", "purpose": "Streamlit dashboard with data visualization. Features: file upload, data display, charts using Plotly, filters, interactive widgets."}
        ]
    },
    # API Templates
    ("api", "python"): {
        "project_name": "RestAPI",
        "tech_stack": ["python", "flask"],
        "files_to_create": [
            {"path": "app.py", "purpose": "Flask REST API with CRUD operations. Features: GET, POST, PUT, DELETE endpoints, JSON responses, error handling, basic authentication."},
            {"path": "models.py", "purpose": "Database models using SQLAlchemy"},
            {"path": "requirements.txt", "purpose": "Dependencies: flask, flask-sqlalchemy, flask-cors"}
        ]
    },
    # CLI Templates
    ("cli", "python"): {
        "project_name": "CliTool",
        "tech_stack": ["python", "click"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Command-line tool using Click. Features: command parsing, help text, arguments/options, colored output, error handling."}
        ]
    },
    # Social Media Templates
    ("social", "html"): {
        "project_name": "SocialApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML social media feed with inline CSS and JS. Features: post creation, like/comment, user profiles, follow button, infinite scroll. Use 'let' for variables, unique function names: createPost(), likePost(id), commentPost(id, text), loadMorePosts()."}
        ]
    },
    # Forum Templates
    ("forum", "html"): {
        "project_name": "ForumApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML forum with inline CSS and JS. Features: topic list, create topic, reply to topic, upvote/downvote, search topics. Use 'let' for variables, unique function names: createTopic(), replyToTopic(id), votePost(id, type), searchTopics(query)."}
        ]
    },
    # Contact/Address Book Templates
    ("contact", "python"): {
        "project_name": "ContactApp",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter contact management app. Features: add contact, edit contact, delete contact, search contacts, export to CSV, import from CSV."}
        ]
    },
    # File Manager Templates
    ("filemanager", "python"): {
        "project_name": "FileManager",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter file manager. Features: browse directories, file operations (copy, move, delete), file search, file preview."}
        ]
    },
    # Expense Tracker Templates
    ("expense", "python"): {
        "project_name": "ExpenseTracker",
        "tech_stack": ["python", "tkinter"],
        "files_to_create": [
            {"path": "main.py", "purpose": "Tkinter expense tracker. Features: add expense with category and date, view expenses by category, monthly summary, export to CSV, data persistence."}
        ]
    },
    ("expense", "html"): {
        "project_name": "ExpenseTracker",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML expense tracker with inline CSS and JS. Features: add expense, category selection, date picker, expense list, category summary chart, local storage. Use 'let' for variables, unique function names: addExpense(), deleteExpense(id), calculateSummary(), renderChart()."}
        ]
    },
    # Habit Tracker Templates
    ("habit", "html"): {
        "project_name": "HabitTracker",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML habit tracker with inline CSS and JS. Features: add habit, mark daily completion, streak counter, progress visualization, local storage. Use 'let' for variables, unique function names: addHabit(name), toggleHabit(id), calculateStreak(id), updateProgress()."}
        ]
    },
    # Recipe App Templates
    ("recipe", "html"): {
        "project_name": "RecipeApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML recipe app with inline CSS and JS. Features: recipe list, add recipe with ingredients and steps, search recipes, favorite recipes, cooking timer. Use 'let' for variables, unique function names: addRecipe(), searchRecipes(query), toggleFavorite(id), startTimer(minutes)."}
        ]
    },
    # Survey/Quiz Extended Templates
    ("survey", "html"): {
        "project_name": "SurveyApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML survey app with inline CSS and JS. Features: multiple question types (text, radio, checkbox), form validation, submit results, thank you message. Use 'let' for variables, unique function names: submitSurvey(), validateForm(), showResults()."}
        ]
    },
    # Resume/CV Templates
    ("resume", "html"): {
        "project_name": "ResumeApp",
        "tech_stack": ["html", "css"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Professional HTML resume/CV with inline CSS. Sections: header, about, experience, education, skills, projects, contact. Print-friendly styling."}
        ]
    },
    # Landing Page Templates
    ("landing", "html"): {
        "project_name": "LandingPage",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Modern landing page with inline CSS and JS. Features: hero section, features, testimonials, pricing, CTA buttons, smooth scroll, mobile responsive. Use 'let' for variables, unique function names: scrollToSection(id), toggleMenu()."}
        ]
    },
}


def _detect_tech(request: str) -> str:
    """Detect the technology/programming language from user request."""
    req = request.lower()
    
    # Web technologies
    if any(k in req for k in ["html", "website", "web page", "webpage"]):
        return "html"
    if any(k in req for k in ["javascript", " js "]):
        return "javascript"
    if "react" in req:
        return "react"
    
    # Mobile technologies
    if "flutter" in req:
        return "flutter"
    if any(k in req for k in ["android", "android studio", "android app"]):
        return "android"
    if any(k in req for k in ["ios", "iphone", "swift"]):
        return "swift"
    
    # Backend technologies
    if "python" in req:
        return "python"
    if any(k in req for k in ["java", "spring", "maven"]):
        return "java"
    if any(k in req for k in ["c#", "csharp", ".net", "dotnet"]):
        return "csharp"
    if any(k in req for k in ["php", "laravel", "composer"]):
        return "php"
    if any(k in req for k in ["ruby", "rails", "gem"]):
        return "ruby"
    if any(k in req for k in ["go", "golang"]):
        return "go"
    if "rust" in req:
        return "rust"
    if "kotlin" in req:
        return "kotlin"
    
    # Modern web technologies
    if any(k in req for k in ["typescript", "ts", "node", "npm", "yarn"]):
        return "typescript"
    
    return "python"  # default


def _detect_project_type(request: str) -> str:
    """Detect the project type from user request."""
    req = request.lower()
    keywords = [
        "calculator", "todo", "quiz", "weather", "snake",
        "login", "portfolio", "chat", "blog", "game", "clock",
        "timer", "notes", "music", "paint", "drawing", "ecommerce", "shop", "store",
        "dashboard", "api", "cli", "social", "forum", "contact", "filemanager", "file manager",
        "expense", "habit", "recipe", "survey", "resume", "landing"
    ]
    for kw in keywords:
        if kw in req:
            # Map multi-word keywords to single-word keys
            if kw == "file manager":
                return "filemanager"
            return kw
    return "project"


def _detect_structure_preference(request: str) -> str:
    """Detect if user wants single-file or multi-file structure."""
    req = request.lower()
    
    # Single-file indicators
    single_file_keywords = [
        "single file", "single-file", "singlefile", "ek file mein", "ek hi file mein",
        "single html", "one file", "one page", "single page", "ek page mein"
    ]
    
    # Multi-file indicators (default)
    multi_file_keywords = [
        "multi file", "multi-file", "separate files", "proper structure", 
        "project structure", "organized", "professional", "production ready"
    ]
    
    # Check for single-file preference first
    for kw in single_file_keywords:
        if kw in req:
            return "single"
    
    # Default to multi-file
    return "multi"


# Single-file templates for when user explicitly requests single-file
SINGLE_FILE_TEMPLATES = {
    ("blog", "html"): {
        "project_name": "BlogWebsite",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML blog with inline CSS and JS. Features: blog post list, read more functionality, search posts, category filter, responsive design. Use 'let' for variables, unique function names: searchPosts(query), filterByCategory(category), loadPost(postId)."}
        ]
    },
    ("chat", "html"): {
        "project_name": "ChatApp",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {"path": "index.html", "purpose": "Single-file HTML chat interface with inline CSS and JS. Features: message input, send button, message display area, timestamp, user name. Use 'let' for variables, unique function names: sendMessage(), displayMessage(text, user), clearInput()."}
        ]
    },
    ("ecommerce", "html"): {
        "project_name": "EcommerceWebsite",
        "tech_stack": ["html", "css", "javascript"],
        "files_to_create": [
            {
                "path": "index.html",
                "purpose": "Complete single-file HTML e-commerce website with inline CSS and JavaScript. Features: product grid with images, product cards with price and add-to-cart button, shopping cart functionality, product search/filter, responsive design. IMPORTANT JavaScript rules: 1) Use 'let' for all variables that change. 2) Unique function names only - no duplicates. 3) Use these function names: addToCart(productId), removeFromCart(productId), updateCartDisplay(), searchProducts(query), filterProducts(category). 4) Do not use 'press' as function name. Must be fully functional."
            }
        ]
    },
}
