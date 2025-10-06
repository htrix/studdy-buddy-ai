import os
import streamlit as st
import pandas as pd
from datetime import datetime
from src.generator.question_generator import QuestionGenerator


def rerun():
    st.session_state['rerun_trigger'] = not st.session_state.get('rerun_trigger',False)


class QuizManager:
    def __init__(self):
        self.questions=[]
        self.user_answers=[]
        self.results=[]

    def generate_questions(self, generator:QuestionGenerator , topic:str , question_type:str , difficulty:str , num_questions:int):
        self.questions=[]
        self.user_answers=[]
        self.results=[]

        # clear previous per-question session keys so old selections don't persist
        for k in list(st.session_state.keys()):
            if k.startswith("mcq_") or k.startswith("fill_blank_"):
                del st.session_state[k]

        try:
            for _ in range(num_questions):
                if question_type == "Multiple Choice":
                    question = generator.generate_mcq(topic,difficulty.lower())

                    self.questions.append({
                        'type' : 'MCQ',
                        'question' : question.question,
                        'options' : question.options,
                        'correct_answer': question.correct_answer
                    })

                else:
                    question = generator.generate_fill_blank(topic,difficulty.lower())

                    self.questions.append({
                        'type' : 'Fill in the blank',
                        'question' : question.question,
                        'correct_answer': question.answer
                    })
        except Exception as e:
            st.error(f"Error generating question {e}")
            return False
        
        return True
    

    def attempt_quiz(self):
        for i, q in enumerate(self.questions):
            st.markdown(f"**Question {i+1} : {q['question']}**")

            if q['type'] == 'MCQ':
                key = f"mcq_{i}"
                # initialize default in session_state so UI doesn't reset
                if key not in st.session_state:
                    st.session_state[key] = q['options'][0] if q.get('options') else ""
                st.radio(
                    f"Select and answer for Question {i+1}",
                    q['options'],
                    key=key
                )

            else:
                key = f"fill_blank_{i}"
                if key not in st.session_state:
                    st.session_state[key] = ""
                st.text_input(
                    f"Fill in the blank for Question {i+1}",
                    key=key
                )

    def evaluate_quiz(self):
        self.results = []
        self.user_answers = []

        for i, q in enumerate(self.questions):
            key = f"mcq_{i}" if q['type'] == 'MCQ' else f"fill_blank_{i}"
            raw_user_ans = st.session_state.get(key, "")
            # record raw answer but store a cleaned version for display/comparison
            self.user_answers.append(raw_user_ans)

            result_dict = {
                'question_number': i + 1,
                'question': q['question'],
                'question_type': q["type"],
                'user_answer': raw_user_ans,
                'correct_answer': q["correct_answer"],
                "is_correct": False
            }

            if q['type'] == 'MCQ':
                result_dict['options'] = q['options']
                # Extract the actual answer text (after any numbering/dash) for comparison/display
                if isinstance(raw_user_ans, str) and '-' in raw_user_ans:
                    selected_text = raw_user_ans.split('-', 1)[-1].strip()
                else:
                    selected_text = str(raw_user_ans).strip()
                result_dict['user_answer'] = selected_text
                correct_text = q["correct_answer"].strip()
                result_dict["is_correct"] = selected_text.lower() == correct_text.lower()
            else:
                result_dict['options'] = []
                result_dict["is_correct"] = raw_user_ans.strip().lower() == q['correct_answer'].strip().lower()

            self.results.append(result_dict)

    def generate_result_dataframe(self):
        if not self.results:
            return pd.DataFrame()
        
        return pd.DataFrame(self.results)
    def save_to_csv(self, filename_prefix="quiz_results"):
        if not self.results:
            st.warning("No results to save !!")
            return None

        # build dataframe from results
        df = self.generate_result_dataframe()
        if df.empty:
            st.warning("No results to save !!")
            return None

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_filename = f"{filename_prefix}_{timestamp}.csv"

        os.makedirs('results', exist_ok=True)
        full_path = os.path.join('results', unique_filename)

        try:
            df.to_csv(full_path, index=False)
            st.success("Results saved successfully.")
            return full_path
        except Exception as e:
            st.error(f"Failed to save results {e}")
            return None
            return None
