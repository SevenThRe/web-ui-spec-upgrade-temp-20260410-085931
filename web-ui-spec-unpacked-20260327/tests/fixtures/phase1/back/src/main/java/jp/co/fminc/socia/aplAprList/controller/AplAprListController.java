package jp.co.fminc.socia.aplAprList.controller;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/aplAprList")
public class AplAprListController {

    /**
     * 申請詳細を表示する
     */
    @PostMapping("/show")
    public String show() {
        return "ok";
    }

    @GetMapping("/status")
    public String status() {
        return "ok";
    }
}
