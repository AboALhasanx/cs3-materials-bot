"""Menu, informational and rating handlers."""

from __future__ import annotations

import random

from global_vars import (
    about_bot_msg,
    back_term1,
    back_term2,
    chose_from,
    networks1_lab_title,
    networks1_theo_title,
    ai_lab_title,
    ai_theo_title,
    software_engineering_lab_title,
    software_engineering_theo_title,
    multimedia_lab_title,
    multimedia_theo_title,
    compilers1_lab_title,
    compilers1_theo_title,
    english_title,
    operations_research_title,
    networks2_lab_title,
    networks2_theo_title,
    data_enc_lab_title,
    data_enc_theo_title,
    data_mining_lab_title,
    data_mining_theo_title,
    dis_db_lab_title,
    dis_db_theo_title,
    compilers2_lab_title,
    compilers2_theo_title,
    web_prog_title,
)
from term1_keyboard import (
    main_term1_keyboard,
    ai_lab_buttons,
    ai_theo_buttons,
    software_eng_lab_buttons,
    software_eng_theo_buttons,
    multimedia_lab_buttons,
    multimedia_theo_buttons,
    networks1_lab_buttons,
    networks1_theo_buttons,
    compilers1_lab_buttons,
    compilers1_theo_buttons,
    operation_research_buttons,
    english_buttons,
)
from term2_keyboard import (
    give_rating,
    main_term2_keyboard,
    main_term_select,
    webProgramming_buttons,
    networks2_lab_buttons,
    networks2_theo_buttons,
    data_mining_lab_buttons,
    data_mining_theo_buttons,
    distributed_databases_lab_buttons,
    distributed_databases_theo_buttons,
    data_encryption_lab_buttons,
    data_encryption_theo_buttons,
    compilers2_lab_buttons,
    compilers2_theo_buttons,
)


def register_navigation_handlers(bot, activity_logger, check_and_respond):
    """Register non-content handlers before the catalog catch-all handler."""

    def reply_with_markup(message, markup):
        bot.reply_to(message, chose_from, reply_markup=markup)

    def register_text_route(text, keyboard_factory):
        def handler(message):
            activity_logger(message)
            check_and_respond(
                message,
                lambda msg: reply_with_markup(msg, keyboard_factory()),
            )

        bot.message_handler(
            func=lambda message, expected=text: message.text == expected
        )(handler)

    def register_command_route(command, keyboard_factory):
        def handler(message):
            activity_logger(message)
            check_and_respond(
                message,
                lambda msg: reply_with_markup(msg, keyboard_factory()),
            )

        bot.message_handler(commands=[command])(handler)

    @bot.message_handler(commands=["start"])
    def send_welcome(message):
        def respond(msg):
            welcome_text = (
                "<b>• شلونهم ابطالنا 🦾\n\n"
                "• اختار من القائمة المادة 🎛⚡️\n\n"
                "<blockquote>👨🏻‍💻المطور : @ab0_alhasan</blockquote>\n\n"
                "<blockquote>💻 قناة المشاريع البرمجية : @CodeLabIQ</blockquote></b>"
            )
            bot.reply_to(
                msg,
                welcome_text,
                parse_mode="HTML",
                reply_markup=main_term_select(),
            )

        activity_logger(message)
        check_and_respond(message, respond)

    @bot.message_handler(commands=["about"])
    @bot.message_handler(func=lambda message: message.text == "🪧 عن البوت 🪧")
    def about_bot(message):
        activity_logger(message)
        bot.reply_to(message, about_bot_msg, parse_mode="HTML")

    @bot.message_handler(func=lambda message: message.text == "تقييم البوت")
    def open_rating_menu(message):
        activity_logger(message)
        check_and_respond(
            message,
            lambda msg: bot.reply_to(
                msg,
                chose_from,
                reply_markup=give_rating(),
            ),
        )

    register_command_route("rating", give_rating)

    @bot.message_handler(
        func=lambda message: message.text
        in {
            "🎖🏆 واحد عراق 😶‍🌫✋🏻",
            "عاش يسطا 👀🔥",
            "الله على الروقان ✨😌",
            "جيد 👍🙂",
            "تحجي صدك 🦦؟",
        }
    )
    def handle_rating(message):
        rating = message.text
        good_responses = ["حبيب اخوك 😇", "حبيبي نورتني ", "صدك جذب تدلل 😊"]
        very_good_responses = [
            "اخويا ياسطا 😎🤙🏻",
            "تسلم يالقالي 😴🫶",
            "نورك هذا لو الشمس؟ عمي منورنا 😔❤️‍🔥",
            "يا هلا وغلا بالعزيز 🫂❤️‍🔥",
            "شهادة اعتزُ بيها 🤝🏻",
            "هاي الوردة تستاهلك 🌹🫴",
        ]
        okay_responses = [
            "خوش 🤨",
            "تمام 🙄",
            "ماشي 🙃",
            "اوك 🌚",
            "شوكران يمحترم 😒",
            "مثل تقديرك 🫠",
        ]

        if rating == "تحجي صدك 🦦؟":
            response_text = (
                "هاي ليش 💔🗿؟ \nراسلني وكلي اذا اكو مشكلة بالبوت @ab0_alhasan"
            )
        elif rating == "الله على الروقان ✨😌":
            response_text = random.choice(good_responses)
        elif rating == "جيد 👍🙂":
            response_text = random.choice(okay_responses)
        else:
            response_text = random.choice(very_good_responses)

        bot.send_message(
            message.chat.id,
            response_text,
            reply_markup=main_term_select(),
        )

    register_command_route("term1", main_term1_keyboard)
    register_text_route("الكورس الاول", main_term1_keyboard)
    register_command_route("term2", main_term2_keyboard)
    register_text_route("الكورس الثاني", main_term2_keyboard)

    term1_routes = (
        (ai_lab_title, ai_lab_buttons),
        (ai_theo_title, ai_theo_buttons),
        (software_engineering_lab_title, software_eng_lab_buttons),
        (software_engineering_theo_title, software_eng_theo_buttons),
        (multimedia_lab_title, multimedia_lab_buttons),
        (multimedia_theo_title, multimedia_theo_buttons),
        (networks1_lab_title, networks1_lab_buttons),
        (networks1_theo_title, networks1_theo_buttons),
        (compilers1_lab_title, compilers1_lab_buttons),
        (compilers1_theo_title, compilers1_theo_buttons),
        (english_title, english_buttons),
        (operations_research_title, operation_research_buttons),
    )
    term2_routes = (
        (web_prog_title, webProgramming_buttons),
        (compilers2_lab_title, compilers2_lab_buttons),
        (compilers2_theo_title, compilers2_theo_buttons),
        (networks2_lab_title, networks2_lab_buttons),
        (networks2_theo_title, networks2_theo_buttons),
        (dis_db_lab_title, distributed_databases_lab_buttons),
        (dis_db_theo_title, distributed_databases_theo_buttons),
        (data_enc_lab_title, data_encryption_lab_buttons),
        (data_enc_theo_title, data_encryption_theo_buttons),
        (data_mining_lab_title, data_mining_lab_buttons),
        (data_mining_theo_title, data_mining_theo_buttons),
    )
    for text, keyboard_factory in (*term1_routes, *term2_routes):
        register_text_route(text, keyboard_factory)

    register_text_route(back_term1, main_term1_keyboard)
    register_text_route(back_term2, main_term2_keyboard)

    @bot.message_handler(
        func=lambda message: message.text
        in {"القائمة الرئيسية", "خروج من التقييم"}
    )
    def return_to_main_menu(message):
        activity_logger(message)
        check_and_respond(
            message,
            lambda msg: bot.reply_to(
                msg,
                "القائمة الرئيسية",
                reply_markup=main_term_select(),
            ),
        )

