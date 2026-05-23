package com.ruoyi.system.mapper;

import java.util.ArrayList;
import java.util.List;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.ruoyi.system.domain.AnaAnnotation;
import org.springframework.stereotype.Component;


@Component
public interface AnaAnnotationMapper  extends BaseMapper<AnaAnnotation>
{
    /**
     * 查询标记
     * 
     * @param id 标记主键
     * @return 标记
     */
    public AnaAnnotation selectAnaAnnotationById(Long id);

    /**
     * 查询标记列表
     * 
     * @param anaAnnotation 标记
     * @return 标记集合
     */
    public List<AnaAnnotation> selectAnaAnnotationList(AnaAnnotation anaAnnotation);

    /**
     * 新增标记
     * 
     * @param anaAnnotation 标记
     * @return 结果
     */
    public int insertAnaAnnotation(AnaAnnotation anaAnnotation);

    /**
     * 修改标记
     * 
     * @param anaAnnotation 标记
     * @return 结果
     */
    public int updateAnaAnnotation(AnaAnnotation anaAnnotation);

    /**
     * 删除标记
     * 
     * @param id 标记主键
     * @return 结果
     */
    public int deleteAnaAnnotationById(Long id);

    /**
     * 批量删除标记
     * 
     * @param ids 需要删除的数据主键集合
     * @return 结果
     */
    public int deleteAnaAnnotationByIds(List<Long> ids);

    void saveList(ArrayList<AnaAnnotation> list);

    int insertOrUpdateAnaAnnotation(AnaAnnotation anaAnnotation);
}
