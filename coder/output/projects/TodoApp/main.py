import tkinter as tk

class TodoApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Todo List App")

        self.tasks = []

        self.task_listbox = tk.Listbox(self.root, width=50)
        self.task_listbox.pack(pady=10)

        self.add_button = tk.Button(self.root, text="Add Task", command=self.add_task)
        self.add_button.pack(side=tk.LEFT, padx=5)

        self.delete_button = tk.Button(self.root, text="Delete Task", command=self.delete_task)
        self.delete_button.pack(side=tk.LEFT, padx=5)

        self.complete_button = tk.Button(self.root, text="Mark Complete", command=self.mark_complete)
        self.complete_button.pack(side=tk.RIGHT, padx=5)

        self.root.mainloop()

    def add_task(self):
        task = self.task_listbox.get(tk.END)
        if task:
            self.tasks.append(task)
            self.task_listbox.insert(tk.END, task)

    def delete_task(self):
        try:
            index = self.task_listbox.curselection()[0]
            del self.tasks[index]
            self.task_listbox.delete(index)
        except IndexError:
            pass

    def mark_complete(self):
        selected_index = self.task_listbox.curselection()
        if selected_index:
            task_to_mark = self.tasks[selected_index[0]]
            index_in_listbox = self.task_listbox.get(0, tk.END).index(task_to_mark)
            self.task_listbox.delete(index_in_listbox)

app = TodoApp()