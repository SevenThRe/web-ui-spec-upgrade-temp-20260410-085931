package jp.co.fminc.socia.dynamicRoute.controller;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{functionId}")
public class DynamicRouteController {

    @PostMapping("/show")
    public String show(@PathVariable String functionId) {
        return resolveFunction(functionId);
    }

    @PostMapping("/status")
    public String status(@PathVariable String functionId) {
        return functionId;
    }

    private String resolveFunction(String functionId) {
        return switch (functionId == null ? "" : functionId.trim()) {
            case "foo" -> "foo";
            case "bar" -> "bar";
            default -> "unknown";
        };
    }
}
